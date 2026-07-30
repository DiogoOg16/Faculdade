import time
import paho.mqtt.client as mqtt

BROKER = "localhost"

client = mqtt.Client()
client.connect(BROKER, 1883, 60)

modo_emergencia = False
pedido_pedestre = False
estado = 0

def on_message(client, userdata, msg):
    global modo_emergencia, pedido_pedestre
    comando = msg.payload.decode()
    print("Comando Recebido:", msg.topic, comando)

    if msg.topic == "semaforo/comando/emergencia":
        modo_emergencia = (comando == "ON")
    elif msg.topic == "semaforo/comando/pedestre":
        pedido_pedestre = True

client.on_message = on_message
client.subscribe("semaforo/comando/emergencia")
client.subscribe("semaforo/comando/pedestre")
client.loop_start()

def delay_interrompivel(segundos):
    passos = int(segundos * 10)
    for _ in range(passos):
        if modo_emergencia:
            return True
        time.sleep(0.1)
    return False

print("Simulador Oficial - Memória Limpa...")

while True:
    if modo_emergencia:
        client.publish("semaforo/protasio", "AMARELO PISCANTE", retain=False)
        client.publish("semaforo/saturnino", "AMARELO PISCANTE", retain=False)
        client.publish("semaforo/pedestre", "AGUARDE", retain=False)
        client.publish("semaforo/log", "EMERGENCIA ATIVA", retain=False)
        time.sleep(0.5)
        continue

    if pedido_pedestre and estado != 6:
        if estado in [0, 2, 4]:
            estado += 1 
        elif estado in [1, 3, 5]:
            estado = 6

    # Máquina de estados pino a pino enviando sem reter dados antigos
    if estado == 0:
        client.publish("semaforo/protasio", "S1: VERDE | S2: VERDE | S3: VERMELHO", retain=False)
        client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO", retain=False)
        client.publish("semaforo/pedestre", "AGUARDE", retain=False)
        client.publish("semaforo/log", "1º Tempo: Protásio Bairro Ativa", retain=False)
        if delay_interrompivel(8): continue
        estado = 1

    elif estado == 1:
        client.publish("semaforo/protasio", "S1: AMARELO | S2: AMARELO | S3: VERMELHO", retain=False)
        client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO", retain=False)
        if delay_interrompivel(3): continue
        estado = 2

    elif estado == 2:
        client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERDE | S3: VERDE", retain=False)
        client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERDE", retain=False)
        client.publish("semaforo/log", "2º Tempo: Cruzamento Protásio/Saturnino", retain=False)
        if delay_interrompivel(8): continue
        estado = 3

    elif estado == 3:
        client.publish("semaforo/protasio", "S1: VERMELHO | S2: AMARELO | S3: AMARELO", retain=False)
        client.publish("semaforo/saturnino", "S4: VERMELHO | S5: AMARELO", retain=False)
        if delay_interrompivel(3): continue
        estado = 4

    elif estado == 4:
        client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO", retain=False)
        client.publish("semaforo/saturnino", "S4: VERDE | S5: VERDE", retain=False)
        client.publish("semaforo/log", "3º Tempo: Fluxo Saturnino", retain=False)
        if delay_interrompivel(5): continue
        estado = 5

    elif estado == 5:
        client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO", retain=False)
        client.publish("semaforo/saturnino", "S4: AMARELO | S5: AMARELO", retain=False)
        if delay_interrompivel(3): continue
        estado = 0

    elif estado == 6:
        client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERDE | S3: VERMELHO", retain=False)
        client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO", retain=False)
        client.publish("semaforo/pedestre", "LIBERADO", retain=False)
        client.publish("semaforo/log", "Pedestre Liberado", retain=False)
        if delay_interrompivel(5): continue
        pedido_pedestre = False
        estado = 0
