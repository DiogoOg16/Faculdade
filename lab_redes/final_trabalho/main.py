import argparse
import socket
import struct
import sys
import os
import zlib

# --- CONFIGURAÇÕES DO PROTOCOLO ---
TIMEOUT_FIXO = 0.100  # 100ms conforme especificação

# --- FUNÇÕES DE MANIPULAÇÃO DE CABEÇALHO ---
def criar_cabecalho(seq, syn, fin, ack, ack_flag, nack, length, payload=b""):
    """
    Monta o cabeçalho de 9 bytes do SRTP e calcula o CRC32.
    Layout: 
    - 2 bytes: SEQ (14 bits) + SYN (1 bit) + FIN (1 bit)
    - 2 bytes: ACK (14 bits) + ACK flag (1 bit) + NACK (1 bit)
    - 1 byte: Length
    - 4 bytes: CRC32
    """
    campo_seq = (seq << 2) | (syn << 1) | fin
    campo_ack = (ack << 2) | (ack_flag << 1) | nack
    
    # Empacota temporariamente com CRC32 zerado para poder calcular o checksum real
    cabecalho_provisorio = struct.pack("!HHBI", campo_seq, campo_ack, length, 0)
    
    # CRC32 calculado sobre cabeçalho + payload
    crc32 = zlib.crc32(cabecalho_provisorio + payload) & 0xffffffff
    
    return struct.pack("!HHBI", campo_seq, campo_ack, length, crc32)

def desempacotar_cabecalho(dados_pacote):
    """
    Valida o CRC32 e extrai os campos do cabeçalho SRTP.
    Se o CRC32 for inválido, retorna None (deve ser descartado silenciosamente).
    """
    if len(dados_pacote) < 9:
        return None

    cabecalho = dados_pacote[:9]
    payload = dados_pacote[9:]
    
    campo_seq, campo_ack, length, crc_recebido = struct.unpack("!HHBI", cabecalho)
    
    # Verifica o CRC32 recalculando-o com o campo do checksum zerado
    cabecalho_zerado = struct.pack("!HHBI", campo_seq, campo_ack, length, 0)
    crc_calculado = zlib.crc32(cabecalho_zerado + payload) & 0xffffffff
    
    if crc_recebido != crc_calculado:
        # Importante: se o CRC for inválido, descarta sem enviar NACK
        return None
        
    # Extração dos bits individuais
    seq = campo_seq >> 2
    syn = (campo_seq >> 1) & 0x1
    fin = campo_seq & 0x1
    
    ack = campo_ack >> 2
    ack_flag = (campo_ack >> 1) & 0x1
    nack = campo_ack & 0x1
    
    return {
        "seq": seq, "syn": syn, "fin": fin, 
        "ack": ack, "ack_flag": ack_flag, "nack": nack, 
        "length": length, "payload": payload
    }

# --- OPERAÇÃO DO SENDER (MODO CONNECT) ---
def executar_sender(host, porta_p, caminho_arquivo):
    if not os.path.exists(caminho_arquivo):
        print(f"Erro: Arquivo '{caminho_arquivo}' não encontrado.")
        sys.exit(1)

    print(f"[Sender] Iniciando conexão com {host}:{porta_p}...")
    
    # Sockets dedicados
    sock_envio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_escuta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_escuta.bind(("0.0.0.0", porta_p + 1))
    sock_escuta.settimeout(TIMEOUT_FIXO)
    
    dest_envio = (host, porta_p)

    # 1. THREE-WAY HANDSHAKE (Estabelecimento)
    # Passo 1: Envia SYN (Janela proposta = 1 para Stop-and-Wait)
    print("[Sender] Enviando SYN...")
    pacote_syn = criar_cabecalho(seq=0, syn=1, fin=0, ack=0, ack_flag=0, nack=0, length=1)
    
    while True:
        sock_envio.sendto(pacote_syn, dest_envio)
        try:
            dados, _ = sock_escuta.recvfrom(1024)
            res = desempacotar_cabecalho(dados)
            if res and res["syn"] == 1 and res["ack_flag"] == 1:
                print(f"[Sender] SYN+ACK recebido. Janela do receiver: {res['length']}")
                break
        except socket.timeout:
            print("[Sender] Timeout no SYN. Retransmitindo...")

    # Passo 3: Envia ACK final do handshake
    pacote_ack_hs = criar_cabecalho(seq=0, syn=0, fin=0, ack=0, ack_flag=1, nack=0, length=0)
    sock_envio.sendto(pacote_ack_hs, dest_envio)
    print("[Sender] Conexão estabelecida! Inciando transferência do arquivo.")

    # 2. TRANSFERÊNCIA DE DADOS (Stop-and-Wait)
    seq_atual = 0
    with open(caminho_arquivo, "rb") as f:
        while True:
            payload = f.read(255)
            length = len(payload)
            
            # Condição de parada de leitura (arquivo acabou)
            # Se o arquivo for múltiplo exato de 255, precisará enviar um pacote de tamanho 0 depois
            if length == 0 and f.tell() == os.path.getsize(caminho_arquivo) and os.path.getsize(caminho_arquivo) % 255 != 0:
                break
                
            pacote = criar_cabecalho(seq=seq_atual, syn=0, fin=0, ack=0, ack_flag=0, nack=0, length=length, payload=payload)
            
            # Loop de retransmissão controlada por Timeout
            while True:
                sock_envio.sendto(pacote, dest_envio)
                try:
                    dados, _ = sock_escuta.recvfrom(1024)
                    res = desempacotar_cabecalho(dados)
                    if res and res["ack_flag"] == 1 and res["ack"] == seq_atual:
                        # ACK correto recebido, avança o número de sequência
                        seq_atual = (seq_atual + 1) % 16384
                        break
                except socket.timeout:
                    print(f"[Sender] Timeout! Retransmitindo pacote SEQ {seq_atual}")
            
            if length < 255:  # Sinalizou o último bloco do arquivo
                break

    print("[Sender] Arquivo enviado com sucesso. Iniciando encerramento (FIN)...")

    # 3. ENCERRAMENTO DE CONEXÃO (Two-way)
    pacote_fin = criar_cabecalho(seq=0, syn=0, fin=1, ack=0, ack_flag=0, nack=0, length=0)
    while True:
        sock_envio.sendto(pacote_fin, dest_envio)
        try:
            dados, _ = sock_escuta.recvfrom(1024)
            res = desempacotar_cabecalho(dados)
            if res and res["fin"] == 1 and res["ack_flag"] == 1:
                print("[Sender] FIN+ACK recebido. Sessão finalizada com sucesso.")
                break
        except socket.timeout:
            print("[Sender] Timeout no FIN. Retransmitindo...")

    sock_envio.close()
    sock_escuta.close()


# --- OPERAÇÃO DO RECEIVER (MODO LISTEN) ---
def executar_receiver(porta_p):
    print(f"[Receiver] Escutando na porta {porta_p} (Aguardando conexões)...")
    
    sock_escuta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_escuta.bind(("0.0.0.0", porta_p))
    
    # 1. HANDSHAKE (Lado Receiver)
    end_sender = None
    while True:
        dados, addr = sock_escuta.recvfrom(1200)
        res = desempacotar_cabecalho(dados)
        if res and res["syn"] == 1:
            print(f"[Receiver] Conexão iniciada por {addr[0]}. Enviando SYN+ACK...")
            end_sender = addr
            # Responde SYN+ACK propondo janela 1
            pacote_syn_ack = criar_cabecalho(seq=0, syn=1, fin=0, ack=0, ack_flag=1, nack=0, length=1)
            sock_escuta.sendto(pacote_syn_ack, (end_sender[0], porta_p + 1))
            break

    # Aguarda o terceiro ACK do handshake
    sock_escuta.settimeout(2.0)  # Tolerância maior apenas para o handshake inicial
    try:
        dados, _ = sock_escuta.recvfrom(1200)
        res = desempacotar_cabecalho(dados)
        if res and res["ack_flag"] == 1:
            print("[Receiver] Handshake concluído. Pronto para receber dados.")
    except socket.timeout:
        print("[Receiver] Aviso: Terceiro passo do Handshake não recebido, prosseguindo por otimismo.")
    
    sock_escuta.settimeout(None)  # Remove timeout para recepção de dados

    # 2. RECEPÇÃO DOS DADOS
    seq_esperado = 0
    buffer_arquivo = bytearray()
    
    while True:
        dados, addr = sock_escuta.recvfrom(1200)
        res = desempacotar_cabecalho(dados)
        
        if not res:
            # Se res for None, o pacote estava corrompido (CRC falhou). Ignora silenciosamente.
            print("[Receiver] Pacote corrompido (CRC inválido) descartado.")
            continue
            
        if res["syn"] == 1:
            # Retransmissão do handshake antigo, reenvia o SYN+ACK
            pacote_syn_ack = criar_cabecalho(seq=0, syn=1, fin=0, ack=0, ack_flag=1, nack=0, length=1)
            sock_escuta.sendto(pacote_syn_ack, (end_sender[0], porta_p + 1))
            continue

        if res["fin"] == 1:
            # Pedido de encerramento recebido!
            print("[Receiver] Solicitação de encerramento (FIN) recebida.")
            pacote_fin_ack = criar_cabecalho(seq=0, syn=0, fin=1, ack=0, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_fin_ack, (end_sender[0], porta_p + 1))
            break

        if res["seq"] == seq_esperado:
            # Pacote na ordem correta
            buffer_arquivo.extend(res["payload"])
            
            # Envia o ACK confirmando este pacote na porta P+1 do remetente
            pacote_ack = criar_cabecalho(seq=0, syn=0, fin=0, ack=seq_esperado, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_ack, (end_sender[0], porta_p + 1))
            
            seq_esperado = (seq_esperado + 1) % 16384
            
            # Se for o último pedaço (Length < 255), processamos e aguardamos o FIN
            if res["length"] < 255:
                print("[Receiver] Último pacote de dados recebido. Gravando em arquivo temporário...")
                with open("arquivo_recebido.bin", "wb") as f:
                    f.write(buffer_arquivo)
        else:
            # Pacote fora de ordem ou duplicado: descarta silenciosamente,
            # mas reenvia o ACK do último pacote confirmado para destravar o transmissor
            ultimo_confirmado = (seq_esperado - 1) % 16384
            pacote_ack = criar_cabecalho(seq=0, syn=0, fin=0, ack=ultimo_confirmado, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_ack, (end_sender[0], porta_p + 1))

    print("[Receiver] Sessão encerrada. Arquivo finalizado com sucesso.")
    sock_escuta.close()


# --- INTERFACE DE LINHA DE COMANDO (CLI) ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SRTP Protocol - Camada de Transporte Confiável sobre UDP")
    
    # Definição dos argumentos
    parser.add_argument("--mode", choices=["saw", "gbn", "sr"], default="saw", help="Modo de operação do protocolo (Padrão: saw)")
    parser.add_argument("--listen-port", type=int, help="Porta para o modo listen (Receiver)")
    parser.add_argument("--host", type=str, help="IP do receiver para o modo connect (Sender)")
    parser.add_argument("--port", type=int, help="Porta do receiver para o modo connect (Sender)")
    parser.add_argument("--file", type=str, help="Caminho do arquivo a ser transferido (Sender)")
    
    args = parser.parse_args()

    if args.mode != "saw":
        print(f"Modo '{args.mode}' mapeado para a Parte 2. Executando exclusivamente 'saw' (Stop-and-Wait).")

    # Verifica o modo de operação com base nos parâmetros passados
    if args.listen_port is not None:
        # Modo Receiver
        executar_receiver(args.listen_port)
    elif args.host and args.port and args.file:
        # Modo Sender
        executar_sender(args.host, args.port, args.file)
    else:
        parser.print_help()
        sys.exit("\nErro: Argumentos inválidos. Use --listen-port para Receiver OU (--host, --port, --file) para Sender.")