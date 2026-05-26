#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>

// ===== DHT11 =====
#define DHTPIN 16
#define DHTTYPE DHT11

// ===== MQ2 =====
#define MQ2_AO 34
#define MQ2_DO 5

// ===== FLAME SENSOR =====
#define FLAME_AO 35
#define FLAME_DO 17

// ===== BUZZER =====
#define BUZZER_PIN 18

// ===== WIFI =====
const char* ssid = "TP-LINK_C5A2";
const char* password = "80437178";

// ===== BACKEND =====
const char* serverUrl = "http://192.168.0.104:3000/api/telemetry";

DHT dht(DHTPIN, DHTTYPE);

// Ngưỡng gas analog
int GAS_THRESHOLD = 1000;

void setup() {
  Serial.begin(115200);
  delay(1000);

  dht.begin();

  pinMode(MQ2_DO, INPUT);
  pinMode(FLAME_DO, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(BUZZER_PIN, LOW);

  WiFi.begin(ssid, password);

  Serial.println("Dang ket noi WiFi...");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi OK");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  Serial.print("Gateway: ");
  Serial.println(WiFi.gatewayIP());
}

void loop() {
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  int gasAnalog = analogRead(MQ2_AO);
  int gasDigital = digitalRead(MQ2_DO);

  int flameAnalog = analogRead(FLAME_AO);
  int flameDigital = digitalRead(FLAME_DO);

  // Gas dùng AO để tránh DO bị chỉnh quá nhạy
  bool gasDetected = (gasAnalog > GAS_THRESHOLD);

  // Flame thường LOW = có lửa
  bool flameDetected = (flameDigital == LOW);

  // Chỉ có gas hoặc có lửa thì còi mới kêu
  if (gasDetected || flameDetected) {
    digitalWrite(BUZZER_PIN, HIGH);
  } else {
    digitalWrite(BUZZER_PIN, LOW);
  }

  if (isnan(temperature)) temperature = 0;
  if (isnan(humidity)) humidity = 0;

  Serial.println("========== SMART HOME ==========");

  Serial.print("Nhiet do: ");
  Serial.print(temperature);
  Serial.println(" *C");

  Serial.print("Do am: ");
  Serial.print(humidity);
  Serial.println(" %");

  Serial.print("MQ2 AO: ");
  Serial.println(gasAnalog);

  Serial.print("MQ2 DO: ");
  Serial.println(gasDigital);

  Serial.print("Flame AO: ");
  Serial.println(flameAnalog);

  Serial.print("Flame DO: ");
  Serial.println(flameDigital);

  Serial.print("Gas: ");
  Serial.println(gasDetected ? "CO GAS/KHOI" : "AN TOAN");

  Serial.print("Lua: ");
  Serial.println(flameDetected ? "CO LUA" : "KHONG CO LUA");

  Serial.print("Coi: ");
  Serial.println((gasDetected || flameDetected) ? "BAT" : "TAT");

  String json = "{";
  json += "\"deviceId\":\"esp32-smart-home\",";
  json += "\"temperature\":" + String(temperature) + ",";
  json += "\"humidity\":" + String(humidity) + ",";
  json += "\"gasAnalog\":" + String(gasAnalog) + ",";
  json += "\"gasDigital\":" + String(gasDigital) + ",";
  json += "\"gasDetected\":" + String(gasDetected ? "true" : "false") + ",";
  json += "\"flameAnalog\":" + String(flameAnalog) + ",";
  json += "\"flameDigital\":" + String(flameDigital) + ",";
  json += "\"flameDetected\":" + String(flameDetected ? "true" : "false");
  json += "}";

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverUrl);
    http.addHeader("Content-Type", "application/json");

    int httpCode = http.POST(json);

    Serial.print("HTTP Response code: ");
    Serial.println(httpCode);

    http.end();
  } else {
    Serial.println("WiFi mat ket noi");
  }

  Serial.println("===============================");
  Serial.println();

  delay(3000);
}