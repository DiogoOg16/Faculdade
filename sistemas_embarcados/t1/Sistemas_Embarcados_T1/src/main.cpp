#include <Arduino.h>
#include <WiFi.h>
#include <ESPAsyncWebServer.h>
#include "FS.h"
#include "SPIFFS.h"

#include <DHT.h>
#include <Adafruit_MPL3115A2.h>
#include <Wire.h>

#define DHTPIN 4       // Pino D4 do ESP32
#define DHTTYPE DHT22  // Definindo o tipo de sensor

#define PIN_MQ7 34      // Pino Analogico para o Monoxido de Carbono
#define MPLTYPE MPL3115A2

// Definições de Pinos e Configurações
#define PIN_RELE 23      // Pino para o rele 
#define PIN_VENTILA 19    // Pino para o Ventilador 
const char* ssid = "diogo";  
const char* password = "diogoogochi";  

AsyncWebServer server(80);

// Variáveis Globais (Compartilhadas entre Tasks e WebServer)
float temp = 0, umid = 0, co = 0, alti = 0, pres = 0;
String statusVentilador = "Desligado";
bool statusRele = false;

// --- Protótipos das Tasks ---
void TaskDHT22(void *pvParameters);
void TaskMQ07(void *pvParameters);
void TaskMPL3115A2(void *pvParameters);
void TaskVentila(void *pvParameters);

// --- Processador de Tags HTML ---
String processor(const String& var) {
  if (var == "TEMP") return String(temp, 1);
  if (var == "UMID") return String(umid, 1);
  if (var == "CO")   return String(co, 1);
  if (var == "ALTI") return String(alti, 1);
  if (var == "PRES") return String(pres, 1);
  if (var == "STATUS_VENT") return statusVentilador;
  if (var == "STATUS_RELE") return statusRele ? "LIGADO" : "DESLIGADO";
  
  if (var == "IMG_VENT") return (temp > 30.0) ? "vent_on" : "vent_off";
  return String();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  pinMode(PIN_VENTILA, OUTPUT);

  // 1. Inicialização SPIFFS
  if(!SPIFFS.begin(true)) { Serial.println("Erro SPIFFS"); return; }

  // 2. Conexão WiFi
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nIP: " + WiFi.localIP().toString());


  server.serveStatic("/", SPIFFS, "/");


  // 3. Rotas do Servidor (Async)
  server.on("/", HTTP_GET, [](AsyncWebServerRequest *request) {
    request->send(SPIFFS, "/index.html", String(), false, processor);
  });
  
  server.on("/novo_estilo.css", HTTP_GET, [](AsyncWebServerRequest *request) {
    request->send(SPIFFS, "/novo_estilo.css", "text/css");
  });

  // Rota para o Botao do rele
  server.on("/rele", HTTP_GET, [](AsyncWebServerRequest *request) {
    statusRele = !statusRele;
    digitalWrite(PIN_RELE, statusRele);
    request->redirect("/");
  });

  //  Criacao das Tasks conforme requisitos 
  xTaskCreate(TaskDHT22, "DHT22", 2048, NULL, 1, NULL);
  xTaskCreate(TaskMQ07, "MQ07", 2048, NULL, 1, NULL);
  xTaskCreate(TaskMPL3115A2, "MPL3115", 2048, NULL, 1, NULL);
  xTaskCreate(TaskVentila, "Ventila", 2048, NULL, 1, NULL);

  server.begin();
}

void loop() {}

DHT dht(DHTPIN, DHTTYPE);
void TaskDHT22(void *pvParameters) {

  /*for (;;) {
    temp = random(200, 350) / 10.0; // simula 20 a 35
    umid = random(400, 800) / 10.0;
    vTaskDelay(1000 / portTICK_PERIOD_MS); // leitura a cada 1s
  }*/

 dht.begin(); // Inicializa o sensor físico
  for (;;) {
    // Leitura real dos sensores
    float t = dht.readTemperature();
    float u = dht.readHumidity();

    // Verifica se a leitura é válida antes de atualizar a global
    if (!isnan(t) && !isnan(u)) {
      temp = t;
      umid = u;
    } else {
      Serial.println("Falha ao ler o DHT22!");
    }

    vTaskDelay(1000 / portTICK_PERIOD_MS); // Requisito: leitura a cada 1s
  }
}

void TaskMQ07(void *pvParameters) {
  
  /*for (;;) {
    co = random(5, 150); // Simula ppm
    vTaskDelay(1000 / portTICK_PERIOD_MS); // Leitura a cada 1s
  }
vTaskDelay(1000 / portTICK_PERIOD_MS);*/
  // Configura a resolução para 12 bits (0-4095)
  analogReadResolution(12);

  for (;;) {
    // Faz uma média de 10 leituras para maior estabilidade
    long soma = 0;
    for(int i = 0; i < 10; i++) {
      soma += analogRead(PIN_MQ7);
      vTaskDelay(10 / portTICK_PERIOD_MS);
    }
    float media = soma / 10.0;

    // Converte para uma escala de 0 a 100% ou PPM aproximado
    // O valor 4095 representa a tensão máxima (3.3V)
    co = (media / 4095.0) * 1000.0; 

    // O MQ-7 é lento, leitura a cada 1 segundo está perfeito
    vTaskDelay(1000 / portTICK_PERIOD_MS);
  }
  
}
Adafruit_MPL3115A2 mpl;

void TaskMPL3115A2(void *pvParameters) {


  Wire.begin(21, 22); // SDA, SCL (padrão ESP32)
    vTaskDelay(2000 / portTICK_PERIOD_MS); // espera estabilizar

  bool sensorOK = mpl.begin();

  if (!sensorOK) {
    Serial.println("MPL3115A2 NAO ENCONTRADO!");
  } else {
    Serial.println("MPL3115A2 OK!");
  }

  for (;;) {
        if (sensorOK) {
      pres = mpl.getPressure() / 100.0; // Pa → hPa
      alti = mpl.getAltitude();
    } else {
      // fallback simulado
      pres = 1013.2 + (random(-10, 10) / 10.0);
      alti = 550.0 + random(-2, 2);
    }

    vTaskDelay(2000 / portTICK_PERIOD_MS);
  }

  

    /*if (!mpl.begin()) {
      pres = 1013.2 + (random(-10, 10) / 10.0);
      alti = 550.0 + (random(-2, 2));
    } else {
      pres = mpl.getPressure() / 100.0;
      alti = mpl.getAltitude();
    }
    vTaskDelay(2000 / portTICK_PERIOD_MS);*/
  
}

void TaskVentila(void *pvParameters) {
  for (;;) {
    if (temp > 30.0) {
      digitalWrite(PIN_VENTILA, HIGH);
      statusVentilador = "LIGADO (Alerta)";
    } else if (temp < 25.0) {
      digitalWrite(PIN_VENTILA, LOW);
      statusVentilador = "Desligado";
    }
    vTaskDelay(500 / portTICK_PERIOD_MS);
  }
}