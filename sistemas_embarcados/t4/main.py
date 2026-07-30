import sys
import cv2
import pickle
import serial
import time
from PyQt5 import QtWidgets, uic
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
import face_recognition

# ==============================================================================
# 1. THREAD DE PROCESSAMENTO DA CÂMERA (Impede a interface de travar)
# ==============================================================================
class CameraThread(QThread):
    # Sinal que enviará o frame processado para a interface gráfica
    frame_signal = pyqtSignal(QImage)
    # Sinal para atualizar as mensagens de status na tela principal
    status_signal = pyqtSignal(str, str) # (Mensagem, Cor)

    def __init__(self):
        super().__init__()
        self.running = True
        self.modo_cadastro = False
        self.faces_cadastradas = []
        self.carregar_banco_faces()
        
        # Inicializa a Serial com o ESP32 (Ajuste a porta COM conforme seu PC)
        try:
            self.serial_esp = serial.Serial('COM3', 115200, timeout=1)
            time.sleep(2) # Aguarda o boot do ESP
        except Exception as e:
            print(f"Aviso: ESP32 não conectado na porta especificada. ({e})")
            self.serial_esp = None

    def carregar_banco_faces(self):
        # Carrega a lista de encodings se ela existir
        try:
            with open("banco_faces.pkl", "rb") as file:
                self.faces_cadastradas = pickle.load(file)
            print(f"Banco de dados carregado. {len(self.faces_cadastradas)} faces encontradas.")
        except FileNotFoundError:
            self.faces_cadastradas = []
            print("Nenhum banco de faces encontrado. Inicializando vazio.")

    def ativar_cadastro(self):
        self.modo_cadastro = True

    def run(self):
        video_capture = cv2.VideoCapture(0)
        
        while self.running:
            ret, frame = video_capture.read()
            if not ret:
                continue

            # Detectar faces no frame atual
            face_locations = face_recognition.face_locations(frame)
            face_encodings = face_recognition.face_encodings(frame, face_locations)

            # LÓGICA 1: MODO CADASTRO (Ativado pelo botão da Interface)
            if self.modo_cadastro:
                if len(face_encodings) > 0:
                    if len(self.faces_cadastradas) < 5:
                        self.faces_cadastradas.append(face_encodings[0])
                        with open("banco_faces.pkl", "wb") as file:
                            pickle.dump(self.faces_cadastradas, file)
                        self.status_signal.emit(f"Cadastrado! ({len(self.faces_cadastradas)}/5)", "green")
                    else:
                        self.status_signal.emit("Limite de 5 rostos atingido!", "orange")
                else:
                    self.status_signal.emit("Nenhuma face detectada para cadastrar.", "red")
                self.modo_cadastro = False

            # LÓGICA 2: MODO RECONHECIMENTO EM TEMPO REAL
            else:
                for face_encoding, face_location in zip(face_encodings, face_locations):
                    top, right, bottom, left = face_location
                    acesso_valido = False

                    if self.faces_cadastradas:
                        # Compara com todas as faces salvas na lista
                        matches = face_recognition.compare_faces(self.faces_cadastradas, face_encoding, tolerance=0.6)
                        if True in matches:
                            acesso_valido = True

                    if acesso_valido:
                        label = "Acesso Liberado"
                        color = (0, 255, 0) # Verde no OpenCV
                        self.status_signal.emit("ACESSO LIBERADO", "green")
                        if self.serial_esp:
                            self.serial_esp.write(b'1') # Envia comando pro ESP32
                    else:
                        label = "Acesso Negado"
                        color = (0, 0, 255) # Vermelho no OpenCV
                        self.status_signal.emit("ACESSO NEGADO", "red")
                        if self.serial_esp:
                            self.serial_esp.write(b'0') # Envia comando pro ESP32

                    # Desenha o retângulo na imagem
                    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                    cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            # Converte o frame do OpenCV (BGR) para o formato do Qt (RGB)
            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            
            # Envia a imagem final processada para a interface
            self.frame_signal.emit(qt_image)
            
        video_capture.release()

    def stop(self):
        self.running = False
        self.wait()


# ==============================================================================
# 2. CONTROLADOR DA INTERFACE GRÁFICA PRINCIPAL
# ==============================================================================
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        # Carrega visualmente o arquivo gerado pelo QtDesigner
        uic.loadUi("mainwindow.ui", self)

        # Configura a Thread da Câmera
        self.camera_thread = CameraThread()
        self.camera_thread.frame_signal.connect(self.atualizar_label_camera)
        self.camera_thread.status_signal.connect(self.atualizar_label_status)
        self.camera_thread.start()

        # Vincula a ação do Botão de Cadastro da Interface (Ajuste o nome do botão se necessário)
        self.btn_capturar.clicked.connect(self.camera_thread.ativar_cadastro)

    def atualizar_label_camera(self, qt_image):
        # Renderiza a imagem da câmera diretamente no QLabel da interface
        # Ajuste 'label_camera' para o objectName que você deu no Qt Designer
        self.label_camera.setPixmap(QPixmap.fromImage(qt_image))

    def atualizar_label_status(self, texto, cor):
        # Atualiza a mensagem na interface gráfica com cores dinâmicas
        # Ajuste 'label_status' para o objectName que você deu no Qt Designer
        self.label_status.setText(texto)
        self.label_status.setStyleSheet(f"color: {cor}; font-weight: bold; font-size: 16px;")

    def closeEvent(self, event):
        # Garante que a câmera feche se o usuário fechar a janela do programa
        self.camera_thread.stop()
        event.accept()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())