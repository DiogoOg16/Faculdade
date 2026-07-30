#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>

// ======================
// CONFIGURAÇÕES DE REDE
// ======================
const char* ssid = "diogo";
const char* password = "diogoogochi";
const char* mqtt_server = "10.188.68.125"; 

WiFiClient espClient;
PubSubClient client(espClient);

#define PCF1 0x38
#define PCF2 0x39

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

void atualizaMaquete() {
    Wire.beginTransmission(PCF1);
    Wire.write(~buffer_pcf1);
    Wire.endTransmission();

    uint8_t envio_pcf2 = buffer_pcf2;
    envio_pcf2 |= (1 << 7); // Mantém pull-up do botão ativo no P7 do PCF2
    Wire.beginTransmission(PCF2);
    Wire.write(~envio_pcf2);
    Wire.endTransmission();
}

// =================================================================
// FUNÇÕES DE MAPEAMENTO REAL DA PCB (CALIBRADO VIA TESTE FÍSICO)
// =================================================================

void setSemaforo1(String cor) {
    // S1 usa: P6 (VERMELHO) e P7 (AMARELO) do PCF1 | P0 (VERDE) do PCF2
    buffer_pcf1 &= ~((1 << 6) | (1 << 7));
    buffer_pcf2 &= ~(1 << 0);

    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 6);
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 7);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 0);
}

void setSemaforo2(String cor) {
    // S2 ocupa estritamente: P1 (VERMELHO), P2 (AMARELO), P3 (VERDE) do PCF2
    buffer_pcf2 &= ~((1 << 1) | (1 << 2) | (1 << 3)); 
    if (cor == "VERMELHO")       buffer_pcf2 |= (1 << 1);
    else if (cor == "AMARELO")   buffer_pcf2 |= (1 << 2);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 3);
}

void setSemaforo3(String cor) {
    // S3 ocupa estritamente: P4 (VERMELHO), P5 (AMARELO), P6 (VERDE) do PCF2
    buffer_pcf2 &= ~((1 << 4) | (1 << 5) | (1 << 6)); 
    if (cor == "VERMELHO")       buffer_pcf2 |= (1 << 4);
    else if (cor == "AMARELO")   buffer_pcf2 |= (1 << 5);
    else if (cor == "VERDE")     buffer_pcf2 |= (1 << 6);
}

void setSemaforo4(String cor) {
    // S4 ocupa estritamente: P3 (VERMELHO), P4 (AMARELO), P5 (VERDE) do PCF1
    buffer_pcf1 &= ~((1 << 3) | (1 << 4) | (1 << 5));
    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 3); 
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 4);
    else if (cor == "VERDE")     buffer_pcf1 |= (1 << 5); 
}

void setSemaforo5(String cor) {
    // S5 ocupa estritamente: P0 (VERMELHO), P1 (AMARELO), P2 (VERDE) do PCF1
    buffer_pcf1 &= ~((1 << 0) | (1 << 1) | (1 << 2));
    if (cor == "VERMELHO")       buffer_pcf1 |= (1 << 0); 
    else if (cor == "AMARELO")   buffer_pcf1 |= (1 << 1);
    else if (cor == "VERDE")     buffer_pcf1 |= (1 << 2); 
}

// =================================================================
// MÁQUINA DE ESTADOS DO HARDWARE 
// =================================================================
void publicaEstado() {
    switch(estado) {
        case 0: // 1º TEMPO (S1 e S2 VERDES)
            setSemaforo1("VERDE");    setSemaforo2("VERDE");    setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERMELHO");
            client.publish("semaforo/protasio", "S1: VERDE | S2: VERDE | S3: VERMELHO");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO");
            client.publish("semaforo/pedestre", "AGUARDE");
            client.publish("semaforo/log", "1º Tempo: Protásio Bairro Ativa");
            break;

        case 1: // AMARELO DO 1º TEMPO (S1 fecha, S2 continua VERDE)
            setSemaforo1("AMARELO");   setSemaforo2("VERDE");   setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO");  setSemaforo5("VERMELHO");
            client.publish("semaforo/protasio", "S1: AMARELO | S2: VERDE | S3: VERMELHO"); 
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO");
            break;

        case 2: // 2º TEMPO (S2, S3, S5 VERDES | S1, S4 VERMELHOS)
            setSemaforo1("VERMELHO"); setSemaforo2("VERDE");    setSemaforo3("VERDE"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERDE | S3: VERDE");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERDE"); 
            client.publish("semaforo/log", "2º Tempo: Cruzamento Protásio/Saturnino");
            break;

        case 3: // AMARELO DO 2º TEMPO (S2 e S3 fecham, S5 continua VERDE)
            setSemaforo1("VERMELHO"); setSemaforo2("AMARELO");   setSemaforo3("AMARELO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: AMARELO | S3: AMARELO");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERDE"); 
            break;

        case 4: // 3º TEMPO (S4 e S5 VERDES)
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("VERDE");    setSemaforo5("VERDE");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO");
            client.publish("semaforo/saturnino", "S4: VERDE | S5: VERDE"); 
            client.publish("semaforo/log", "3º Tempo: Fluxo Saturnino");
            break;

        case 5: // AMARELO DO 3º TEMPO (S4 e S5 fecham juntos)
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("AMARELO");  setSemaforo5("AMARELO");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO"); 
            client.publish("semaforo/saturnino", "S4: AMARELO | S5: AMARELO");
            break;

        case 6: // CHAVE PEDESTRE (TODOS EM VERMELHO PARA TRAVESSIA SEGURA)
            setSemaforo1("VERMELHO"); setSemaforo2("VERMELHO"); setSemaforo3("VERMELHO"); 
            setSemaforo4("VERMELHO"); setSemaforo5("VERMELHO");
            client.publish("semaforo/protasio", "S1: VERMELHO | S2: VERMELHO | S3: VERMELHO");
            client.publish("semaforo/saturnino", "S4: VERMELHO | S5: VERMELHO");
            client.publish("semaforo/pedestre", "LIBERADO");
            client.publish("semaforo/log", "Pedestre Liberado");
            break;
    }
    atualizaMaquete();
}

void callback(char* topic, byte* payload, unsigned int length) {
    String msg = "";
    for(unsigned int i=0; i<length; i++) msg += (char)payload[i];
    
    if(String(topic) == "semaforo/comando/emergencia") {
        emergencia = (msg == "ON");
        if (!emergencia) { estado = 0; ultimoEstado = millis(); publicaEstado(); }
    }
    if(String(topic) == "semaforo/comando/pedestre") {
        pedidoPedestre = true;
    }
}

void conectaWifi() {
    WiFi.begin(ssid, password);
    while(WiFi.status() != WL_CONNECTED) delay(500);
}

void conectaMQTT() {
    while(!client.connected()) {
        if(client.connect("ESP32Semaforo")) {
            client.subscribe("semaforo/comando/emergencia");
            client.subscribe("semaforo/comando/pedestre");
        } else {
            delay(2000);
        }
    }
}

void setup() {
    Serial.begin(115200);
    Wire.begin(21, 22);
    
    buffer_pcf1 = 0x00; buffer_pcf2 = 0x00;
    atualizaMaquete();

    conectaWifi();
    client.setServer(mqtt_server, 1883);
    client.setCallback(callback);
    conectaMQTT();

    ultimoEstado = millis();
    publicaEstado();
}

void loop() {
    if(!client.connected()) conectaMQTT();
    client.loop();

    // Leitura do botão físico na Maquete (P7 do PCF2)
    static bool ultimoBotao = HIGH;
    Wire.requestFrom(PCF2, 1);
    if(Wire.available()) {
        bool botaoAtual = (Wire.read() & (1 << 7)) ? HIGH : LOW;
        if(botaoAtual == LOW && ultimoBotao == HIGH) {
            pedidoPedestre = true;
            client.publish("semaforo/comando/pedestre", "SOLICITAR");
        }
        ultimoBotao = botaoAtual;
    }

    if(emergencia) {
        static unsigned long t = 0;
        if(millis() - t > 500) {
            t = millis();
            pisca_ligado = !pisca_ligado;
            if(pisca_ligado) {
                setSemaforo1("AMARELO"); setSemaforo2("AMARELO"); setSemaforo3("AMARELO"); setSemaforo4("AMARELO"); setSemaforo5("AMARELO");
                client.publish("semaforo/protasio", "S1,S2,S3: AMARELO PISCANTE");
                client.publish("semaforo/saturnino", "S4,S5: AMARELO PISCANTE");
            } else {
                buffer_pcf1 &= ~0xFF;
                buffer_pcf2 &= ~0x7F; // Preserva o pino 7 do botão ativo
            }
            atualizaMaquete();
        }
        return;
    }

    // Interrupção Assíncrona do Pedestre via Hardware
    if(pedidoPedestre && estado != 6) {
        if(estado == 0 || estado == 2 || estado == 4) {
            estado++; 
            ultimoEstado = millis();
            publicaEstado();
            return;
        }
        if((estado == 1 || estado == 3 || estado == 5) && (millis() - ultimoEstado > 3000)) {
            estado = 6; 
            ultimoEstado = millis();
            publicaEstado();
            return;
        }
    }

    // Temporizações Oficiais da Máquina de Estados
    switch(estado) {
        case 0: // 1º Tempo (8s)
            if(millis() - ultimoEstado > 8000) { estado = 1; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 1: // Amarelo (3s)
            if(millis() - ultimoEstado > 3000) { estado = 2; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 2: // 2º Tempo (8s)
            if(millis() - ultimoEstado > 8000) { estado = 3; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 3: // Amarelo (3s)
            if(millis() - ultimoEstado > 3000) { estado = 4; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 4: // 3º Tempo (5s)
            if(millis() - ultimoEstado > 5000) { estado = 5; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 5: // Amarelo (3s)
            if(millis() - ultimoEstado > 3000) { estado = 0; ultimoEstado = millis(); publicaEstado(); }
            break;
        case 6: // Pedestre Ativo (5s)
            if(millis() - ultimoEstado > 5000) {
                pedidoPedestre = false;
                estado = 0; 
                ultimoEstado = millis();
                publicaEstado();
            }
            break;
    }
}
