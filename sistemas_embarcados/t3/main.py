import sys
from PyQt5.QtWidgets import QApplication, QMainWindow
from PyQt5.uic import loadUi
from PyQt5.QtCore import pyqtSignal

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORTA = 1883


class Janela(QMainWindow):

    # Sinais para comunicação segura entre a Thread do MQTT e a Interface Gráfica
    atualizaPed = pyqtSignal(str)
    atualizaPro = pyqtSignal(str)
    atualizaSat = pyqtSignal(str)
    atualizaGeralLog = pyqtSignal(str)

    def __init__(self):
        super().__init__()

        loadUi("mainwindow.ui", self)

        # Conecta de forma segura os sinais aos métodos de atualização de texto
        self.atualizaPed.connect(self.ped_v.setPlainText)
        self.atualizaPro.connect(self.pro_v.setPlainText) # Garante que a atualização ocorra na Thread principal
        self.atualizaSat.connect(self.sat_v.setPlainText)
        
        self.atualizaGeralLog.connect(self.log_ped.setPlainText)
        self.atualizaGeralLog.connect(self.log_sat.setPlainText)
        self.atualizaGeralLog.connect(self.log_emer.setPlainText)

        # Inicialização
        self.atualizaGeralLog.emit("Sistema Inicializado")

        # MQTT
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

        self.client.connect(BROKER, PORTA, 60)
        self.client.loop_start()

        # Botões
        self.emer_on.clicked.connect(self.emergencia_on)
        self.emer_off.clicked.connect(self.emergencia_off)
        self.solicitar.clicked.connect(self.solicitar_travessia)

    def on_connect(self, client, userdata, flags, rc):
        print("Conectado ao broker")
        client.subscribe("semaforo/pedestre")
        client.subscribe("semaforo/protasio")
        client.subscribe("semaforo/saturnino")
        client.subscribe("semaforo/log")

    def on_message(self, client, userdata, msg):
        valor = msg.payload.decode()
        print("Recebido:", msg.topic, valor)

        # CORREÇÃO CRÍTICA: Sempre utilize .emit() dentro de on_message para evitar o crash de Threads do Qt
        if msg.topic == "semaforo/pedestre":
            self.atualizaPed.emit(valor)
        elif msg.topic == "semaforo/protasio":
            self.atualizaPro.emit(valor) # Corrigido aqui de setPlainText para emit
        elif msg.topic == "semaforo/saturnino":
            self.atualizaSat.emit(valor)
        elif msg.topic == "semaforo/log":
            self.atualizaGeralLog.emit(valor)

    # ======================
    # BOTÕES DE COMANDO
    # ======================
    def emergencia_on(self):
        print("Emergência ON")
        self.client.publish("semaforo/comando/emergencia", "ON")

    def emergencia_off(self):
        print("Emergência OFF")
        self.client.publish("semaforo/comando/emergencia", "OFF")

    def solicitar_travessia(self):
        print("Travessia solicitada")
        self.client.publish("semaforo/comando/pedestre", "SOLICITAR")


app = QApplication(sys.argv)
janela = Janela()
janela.show()
sys.exit(app.exec_())
