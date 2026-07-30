import argparse
import socket
import struct
import sys
import os
import zlib

# --- CONFIGURAÇÕES DO PROTOCOLO ---
TIMEOUT_FIXO = 0.100  # 100ms conforme especificação do guião

def criar_cabecalho(seq, syn, fin, ack, ack_flag, nack, length, payload=b""):
    """
    Monta o cabeçalho de 9 bytes do SRTP e calcula o CRC32 de forma estrita.
    """
    campo_seq = (seq << 2) | (syn << 1) | fin
    campo_ack = (ack << 2) | (ack_flag << 1) | nack
    
    # GARANTIA ABSOLUTA: Converte o payload para bytes puros se for string
    if isinstance(payload, str):
        payload = payload.encode('utf-8', errors='ignore')
    elif not isinstance(payload, (bytes, bytearray)):
        payload = bytes(payload)
        
    # Garante que o length no cabeçalho condiz exatamente com o tamanho real dos bytes do payload
    if length is None:
        length = len(payload)
    elif length != len(payload):
        if len(payload) < length:
            payload = payload.ljust(length, b"\x00")
        else:
            payload = payload[:length]

    if not 0 <= length <= 255:
        raise ValueError("O campo length deve caber em 1 byte (0-255).")

    # Empacota temporariamente com CRC32 zerado para calcular o checksum real
    cabecalho_provisorio = struct.pack("!HHBI", campo_seq, campo_ack, length, 0)
    
    # Junta os buffers de bytes e calcula o CRC32 (garantindo que é unsigned de 32 bits)
    dados_totais = cabecalho_provisorio + payload
    crc32 = zlib.crc32(dados_totais) & 0xffffffff
    
    return struct.pack("!HHBI", campo_seq, campo_ack, length, crc32) + payload

def desempacotar_cabecalho(dados_pacote):
    """
    Valida o CRC32 e extrai os campos do cabeçalho SRTP de forma estrita,
    truncando qualquer lixo ou preenchimento (padding) adicionado pela rede.
    """
    if len(dados_pacote) < 9:
        return None

    dados_pacote = bytes(dados_pacote)
    cabecalho = dados_pacote[:9]
    
    # Desenvelopa os metadados
    campo_seq, campo_ack, length, crc_recebido = struct.unpack("!HHBI", cabecalho)
    
    # CORREÇÃO CRÍTICA: O payload real DEVE ter apenas o tamanho indicado em 'length'.
    # Ignora qualquer byte extra que o socket UDP possa ter trazido no fim.
    payload = dados_pacote[9:9+length]
    
    # Recalcula o CRC32 colocando 0 no campo do checksum sobre o bloco exato
    cabecalho_zerado = struct.pack("!HHBI", campo_seq, campo_ack, length, 0)
    dados_totais_calculo = cabecalho_zerado + payload
    crc_calculado = zlib.crc32(dados_totais_calculo) & 0xffffffff
    
    crc_recebido = crc_recebido & 0xffffffff
    
    if crc_recebido != crc_calculado:
        # Se falhar, tentamos calcular com o buffer completo para diagnóstico secundário
        crc_calculado_alt = zlib.crc32(cabecalho_zerado + dados_pacote[9:]) & 0xffffffff
        if crc_recebido == crc_calculado_alt:
            payload = dados_pacote[9:]
            length = len(payload)
        else:
            print(f"[DEBUG] CRC inválido! Recebido: {crc_recebido} | Calculado (Estrito): {crc_calculado} | Calculado (Cru): {crc_calculado_alt}")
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

    tamanho_total = os.path.getsize(caminho_arquivo)
    print(f"[Sender] Iniciando conexão com {host}:{porta_p} para enviar {tamanho_total} bytes...")
    
    sock_envio = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_escuta = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock_escuta.bind(("0.0.0.0", porta_p + 1))
    sock_escuta.settimeout(TIMEOUT_FIXO)
    
    dest_envio = (host, porta_p)

    # 1. THREE-WAY HANDSHAKE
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

    pacote_ack_hs = criar_cabecalho(seq=0, syn=0, fin=0, ack=0, ack_flag=1, nack=0, length=0)
    sock_envio.sendto(pacote_ack_hs, dest_envio)
    print("[Sender] Conexão estabelecida! Iniciando transferência.")

    # 2. TRANSFERÊNCIA DE DADOS (Stop-and-Wait)
    seq_atual = 0
    bytes_enviados = 0
    
    with open(caminho_arquivo, "rb") as f:
        while True:
            payload = f.read(255)
            length = len(payload)
            
            # Se o ficheiro terminou e não é múltiplo exato de 255, saímos do ciclo
            if length == 0 and bytes_enviados == tamanho_total and tamanho_total % 255 != 0:
                break
                
            pacote = criar_cabecalho(seq=seq_atual, syn=0, fin=0, ack=0, ack_flag=0, nack=0, length=length, payload=payload)
            
            while True:
                sock_envio.sendto(pacote, dest_envio)
                try:
                    dados, _ = sock_escuta.recvfrom(1024)
                    res = desempacotar_cabecalho(dados)
                    if res and res["ack_flag"] == 1 and res["ack"] == seq_atual:
                        bytes_enviados += length
                        seq_atual = (seq_atual + 1) % 16384
                        break
                except socket.timeout:
                    print(f"[Sender] Timeout! Retransmitindo pacote SEQ {seq_atual}")
            
            if length < 255:  # Último bloco enviado
                break

    print("[Sender] Arquivo transferido. Iniciando encerramento (FIN)...")

    # 3. ENCERRAMENTO (Two-way)
    pacote_fin = criar_cabecalho(seq=0, syn=0, fin=1, ack=0, ack_flag=0, nack=0, length=0)
    while True:
        sock_envio.sendto(pacote_fin, dest_envio)
        try:
            dados, _ = sock_escuta.recvfrom(1024)
            res = desempacotar_cabecalho(dados)
            if res and res["fin"] == 1 and res["ack_flag"] == 1:
                print("[Sender] FIN+ACK recebido. Sessão encerrada com sucesso.")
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
            pacote_syn_ack = criar_cabecalho(seq=0, syn=1, fin=0, ack=0, ack_flag=1, nack=0, length=1)
            sock_escuta.sendto(pacote_syn_ack, (end_sender[0], porta_p + 1))
            break

    sock_escuta.settimeout(2.0)
    try:
        dados, _ = sock_escuta.recvfrom(1200)
        res = desempacotar_cabecalho(dados)
        if res and res["ack_flag"] == 1:
            print("[Receiver] Handshake concluído com sucesso.")
    except socket.timeout:
        print("[Receiver] Aviso: Terceiro passo do Handshake não avistado, prosseguindo.")
    
    sock_escuta.settimeout(None)

    # 2. RECEPÇÃO DOS DADOS
    seq_esperado = 0
    buffer_arquivo = bytearray()
    
    while True:
        dados, addr = sock_escuta.recvfrom(1500)
        res = desempacotar_cabecalho(dados)
        
        if not res:
            # Mantém em silêncio conforme especificação, print apenas para o teu debug atual
            continue
            
        if res["syn"] == 1:
            pacote_syn_ack = criar_cabecalho(seq=0, syn=1, fin=0, ack=0, ack_flag=1, nack=0, length=1)
            sock_escuta.sendto(pacote_syn_ack, (end_sender[0], porta_p + 1))
            continue

        if res["fin"] == 1:
            print("[Receiver] Solicitação de encerramento (FIN) recebida.")
            pacote_fin_ack = criar_cabecalho(seq=0, syn=0, fin=1, ack=0, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_fin_ack, (end_sender[0], porta_p + 1))
            break

        if res["seq"] == seq_esperado:
            buffer_arquivo.extend(res["payload"])
            
            # Envia confirmação (ACK)
            pacote_ack = criar_cabecalho(seq=0, syn=0, fin=0, ack=seq_esperado, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_ack, (end_sender[0], porta_p + 1))
            
            print(f"[Receiver] Pacote SEQ {seq_esperado} recebido e confirmado.")
            seq_esperado = (seq_esperado + 1) % 16384
            
            if res["length"] < 255:
                print("[Receiver] Gravação do arquivo recebido concluída.")
                with open("arquivo_recebido.bin", "wb") as f:
                    f.write(buffer_arquivo)
        else:
            # Duplicados
            ultimo_confirmado = (seq_esperado - 1) % 16384
            pacote_ack = criar_cabecalho(seq=0, syn=0, fin=0, ack=ultimo_confirmado, ack_flag=1, nack=0, length=0)
            sock_escuta.sendto(pacote_ack, (end_sender[0], porta_p + 1))

    print("[Receiver] Processo terminado. Arquivo gravado com sucesso.")
    sock_escuta.close()

# --- INTERFACE DE LINHA DE COMANDO (CLI) ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SRTP Protocol - Camada de Transporte Confiável sobre UDP")
    
    parser.add_argument("--mode", choices=["saw", "gbn", "sr"], default="saw", help="Modo de operação")
    parser.add_argument("--listen-port", type=int, help="Porta do Receiver")
    parser.add_argument("--host", type=str, help="IP do Receiver")
    parser.add_argument("--port", type=int, help="Porta do Receiver")
    parser.add_argument("--file", type=str, help="Arquivo a transferir")
    
    args = parser.parse_args()

    if args.listen_port is not None:
        executar_receiver(args.listen_port)
    elif args.host and args.port and args.file:
        executar_sender(args.host, args.port, args.file)
    else:
        parser.print_help()
        sys.exit("\nErro: Parâmetros incorretos.")