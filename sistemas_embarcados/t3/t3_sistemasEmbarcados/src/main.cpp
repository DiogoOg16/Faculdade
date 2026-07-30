#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>

// ======================
// CONFIGURAÇÕES DE PINOS
// ======================
#define PINO_BOTAO 5  // <-- O botão está fisicamente aqui!
#define PCF1 0x38
#define PCF2 0x39

// ======================
// CONFIGURAÇÕES DE REDE
// ======================
const char* ssid = "diogo";
const char* password = "diogoogochi";
const char* mqtt_server = "10.130.104.253"; 

WiFiClient espClient;
PubSubClient client(espClient);

// ======================
// VARIÁVEIS DE CONTROLE
// ======================
bool emergencia = false;
bool pedidoPedestre = false;
unsigned long ultimoEstado = 0;
int estado = 0; 

uint8_t buffer_pcf1 = 0x00;
uint8_t buffer_pcf2 = 0x00;
bool pisca_ligado = false;

// Controle de Debounce do botão físico
unsigned long ultimaLeituraBotao = 0;
int ultimoEstadoBotao = HIGH; 

void atualizaMaquete() {
    // Transmissão para o PCF1
    Wire.beginTransmission(PCF1);
    Wire.write(~buffer_pcf1);
    uint8_t erro1 = Wire.endTransmission();
    if(erro1 != 0) {
        Serial.printf("[ERRO I2C] PCF1 (0x38) nao respondeu. Codigo de erro: %d\n", erro1);
    }
    delayMicroseconds(50); 

    // Transmissão para o PCF2 (Apenas LEDs agora!)
    Wire.beginTransmission(PCF2);
    Wire.write(~buffer_pcf2);
    uint8_t erro2 = Wire.endTransmission();
    if(erro2 != 0) {
        Serial.printf("[ERRO I2C] PCF2 (0x39) nao respondeu. Codigo de erro: %d\n", erro2);
    }
    delayMicroseconds(50); 
}

// =================================================================
// FUNÇÕES DE MAPEAMENTO DOS SEMÁFOROS
// =================================================================
void setSemaforo1(String cor) {
    buffer_pcf1 &= ~((1 << 6) | (1 << 7));
    buffer_pcf2 &= ~(1 << 0);
    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 6);
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 7);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 0);
}

void setSemaforo2(String cor) {
    buffer_pcf2 &= ~((1 << 1) | (1 << 2) | (1 << 3)); 
    if (cor == "VERMELHO")       buffer_pcf2 |= (1 << 1);
    else if (cor == "AMARELO")   buffer_pcf2 |= (1 << 2);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 3);
}

void setSemaforo3(String cor) {
    buffer_pcf2 &= ~((1 << 4) | (1 << 5) | (1 << 6)); 
    if (cor == "VERMELHO")       buffer_pcf2 |= (1 << 4);
    else if (cor == "AMARELO")   buffer_pcf2 |= (1 << 5);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 6);
}

void setSemaforo4(String cor) {
    buffer_pcf1 &= ~((1 << 3) | (1 << 4) | (1 << 5));
    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 3); 
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 4);
    else if (cor == "VERDE")     buffer_pcf1 |= (1 << 5); 
}

void setSemaforo5(String cor) {
    buffer_pcf1 &= ~((1 << 0) | (1 << 1) | (1 << 2));
    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 0); 
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 1);
    else if (cor == "VERDE")     buffer_pcf1 |= (1 << 2); 
}

void publicaEstado() {
    Serial.printf("\n[MÁQUINA] Trocando para o Estado %d...\n", estado);
    
    switch(estado) {
        case 0:
            setSemaforo1("VERDE");    setSemaforo2("VERDE");    setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERMELHO");
            client.publish("semaforo/protasio", "S1: VERDE | S2: VERDE | S3: VERMELHO");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO");
            client.publish("semaforo/pedestre", "AGUARDE");
            break;
        case 1:
            setSemaforo1("AMARELO");   setSemaforo2("VERDE");   setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO");  setSemaforo5("VERMELHO");
            client.publish("semaforo/protasio", "S1: AMARELO | S2: VERDE | S3: VERMELHO"); 
            break;
        case 2:
            setSemaforo1("VERMELHO"); setSemaforo2("VERDE");    setSemaforo3("VERDE"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERDE | S3: VERDE");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERDE"); 
            break;
        case 3:
            setSemaforo1("VERMELHO"); setSemaforo2("AMARELO");   setSemaforo3("AMARELO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: AMARELO | S3: AMARELO");
            break;
        case 4:
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("VERDE");    setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO");
            client.publish("semaforo/saturnino", "S4: VERDE | S5: VERDE"); 
            break;
        case 5:
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("AMARELO");  setSemaforo5("AMARELO");
            client.publish("semaforo/saturnino", "S4: AMARELO | S5: AMARELO");
            break;
        case 6:
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERMELHO"); 
            client.publish("semaforo/pedestre", "LIBERADO");
            break;
    }
    atualizaMaquete();
}

void callback(char* topic, byte* payload, unsigned int length) {
    String msg = "";
    for(unsigned int i=0; i<length; i++) msg += (char)payload[i];
    msg.trim();
    msg.toUpperCase();
    
    Serial.printf("\n[MQTT] Mensagem Recebida -> Topico: %s | Conteudo: %s\n", topic, msg.c_str());

    if(String(topic) == "semaforo/comando/emergencia") {
        emergencia = (msg == "ON");
        if (!emergencia) { estado = 0; ultimoEstado = millis(); publicaEstado(); }
    }
    if(String(topic) == "semaforo/comando/pedestre") {
        pedidoPedestre = true;
        Serial.println("[LÓGICA] Comando de pedestre setado para TRUE via MQTT!");
    }
}

void conectaWifi() {
    Serial.print("[REDE] Conectando ao Wi-Fi...");
    WiFi.begin(ssid, password);
    int tentativas = 0;
    while(WiFi.status() != WL_CONNECTED && tentativas < 20) {
        delay(500);
        Serial.print(".");
        tentativas++;
    }
    if(WiFi.status() == WL_CONNECTED) {
        Serial.println("\n[REDE] Wi-Fi Conectado com sucesso!");
    } else {
        Serial.println("\n[REDE] Falha critica ao conectar no Wi-Fi!");
    }
}

void conectaMQTT() {
    Serial.println("[MQTT] Tentando conectar ao Broker...");
    int tentativas = 0;
    while(!client.connected() && tentativas < 5) {
        if(client.connect("ESP32Semaforo")) {
            Serial.println("[MQTT] Broker Conectado e Inscrito nos topicos!");
            client.subscribe("semaforo/comando/emergencia");
            client.subscribe("semaforo/comando/pedestre");
        } else {
            Serial.printf("[MQTT] Falha de conexao, rc=%d. Tentando de novo...\n", client.state());
            delay(1500);
            tentativas++;
        }
    }
}

void setup() {
    Serial.begin(115200);
    delay(1000); 
    Serial.println("\n\n=== BOOT INICIADO (BOTÃO INTERNO NA GPIO 5) ===");

    // Configura o pino físico do ESP32 como Entrada com Pull-Up interno!
    pinMode(PINO_BOTAO, INPUT_PULLUP);

    Wire.begin(21, 22);
    Wire.setClock(100000);
    Wire.setTimeOut(50); 
    delay(200);

    conectaWifi();
    client.setServer(mqtt_server, 1883);
    client.setCallback(callback);
    conectaMQTT();

    buffer_pcf1 = 0x00; 
    buffer_pcf2 = 0x00;
    atualizaMaquete();

    ultimoEstado = millis();
    publicaEstado();
    Serial.println("=== CONFIGURAÇÃO INICIAL CONCLUÍDA ===");
}

void loop() {
    if (WiFi.status() != WL_CONNECTED) conectaWifi();
    if (!client.connected()) conectaMQTT();
    client.loop();

    // =================================================================
    // LEITURA DIRETA DO BOTÃO FÍSICO (GPIO 5) COM DEBOUNCE
    // =================================================================
    if (!emergencia && millis() - ultimaLeituraBotao > 50) {
        // Lê o pino digital do próprio ESP32
        int estadoAtualBotao = digitalRead(PINO_BOTAO);

        // Detecta a transição: estava solto (HIGH) e foi apertado (LOW)
        if (ultimoEstadoBotao == HIGH && estadoAtualBotao == LOW) {
            if (!pedidoPedestre && estado != 6) {
                pedidoPedestre = true;
                Serial.println("\n[HARDWARE] Botao na GPIO 5 pressionado! Solicitando travessia...");
                client.publish("semaforo/comando/pedestre", "SOLICITAR");
            }
            // Trava por 2 segundos para evitar cliques múltiplos/ruído
            ultimaLeituraBotao = millis() + 2000;
        }
        ultimoEstadoBotao = estadoAtualBotao;
    }

    // =================================================================
    // MODO EMERGÊNCIA
    // =================================================================
    if(emergencia) {
        static unsigned long t = 0;
        if(millis() - t > 500) {
            t = millis();
            pisca_ligado = !pisca_ligado;
            if(pisca_ligado) {
                setSemaforo1("AMARELO"); setSemaforo2("AMARELO"); setSemaforo3("AMARELO"); setSemaforo4("AMARELO"); setSemaforo5("AMARELO");
            } else {
                buffer_pcf1 &= ~0xFF; buffer_pcf2 &= ~0xFF; 
            }
            atualizaMaquete();
        }
        return;
    }

    // =================================================================
    // LÓGICA ASSÍNCRONA DO PEDESTRE
    // =================================================================
    if(pedidoPedestre && estado != 6) {
        if(estado == 0 || estado == 2 || estado == 4) {
            estado++; ultimoEstado = millis(); publicaEstado();
        }
        if((estado == 1 || estado == 3 || estado == 5) && (millis() - ultimoEstado > 3000)) {
            estado = 6; ultimoEstado = millis(); publicaEstado();
        }
    }

    // =================================================================
    // MÁQUINA DE ESTADOS DO SEMÁFORO
    // =================================================================
    switch(estado) {
        case 0: if(millis() - ultimoEstado > 8000) { estado = 1; ultimoEstado = millis(); publicaEstado(); } break;
        case 1: if(millis() - ultimoEstado > 3000) { estado = 2; ultimoEstado = millis(); publicaEstado(); } break;
        case 2: if(millis() - ultimoEstado > 8000) { estado = 3; ultimoEstado = millis(); publicaEstado(); } break;
        case 3: if(millis() - ultimoEstado > 3000) { estado = 4; ultimoEstado = millis(); publicaEstado(); } break;
        case 4: if(millis() - ultimoEstado > 5000) { estado = 5; ultimoEstado = millis(); publicaEstado(); } break;
        case 5: if(millis() - ultimoEstado > 3000) { estado = 0; ultimoEstado = millis(); publicaEstado(); } break;
        case 6: if(millis() - ultimoEstado > 5000) { pedidoPedestre = false; estado = 0; ultimoEstado = millis(); publicaEstado(); } break;
    }

    delay(20); 
}