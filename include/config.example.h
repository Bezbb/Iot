#pragma once

// Copy this file to include/config.h, then update WiFi and backend IP.
#define WIFI_SSID "YOUR_WIFI_NAME"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
#define API_BASE_URL "http://YOUR_COMPUTER_IP:3000"

#define DEVICE_ID "esp32-smart-home"
#define ROOM_NAME "Phong khach"
#define FIRMWARE_VERSION "2.0.0"

constexpr uint8_t DHT_PIN = 16;
constexpr uint8_t DHT_TYPE = DHT11;
constexpr uint8_t MQ2_ANALOG_PIN = 34;
constexpr uint8_t MQ2_DIGITAL_PIN = 5;
constexpr uint8_t FLAME_DIGITAL_PIN = 35;

constexpr uint8_t BUZZER_PIN = 18;
constexpr uint8_t LIGHT_RELAY_PIN = 19;
constexpr uint8_t FAN_RELAY_PIN = 23;

constexpr bool BUZZER_ACTIVE_LOW = false;
constexpr bool RELAY_ACTIVE_LOW = false;

constexpr unsigned long SENSOR_INTERVAL_MS = 2000;
constexpr unsigned long TELEMETRY_INTERVAL_MS = 3000;
constexpr unsigned long COMMAND_INTERVAL_MS = 2000;
constexpr unsigned long WIFI_RETRY_INTERVAL_MS = 8000;
constexpr unsigned long HTTP_TIMEOUT_MS = 2500;

constexpr int GAS_ANALOG_ALERT_LEVEL = 1800;
constexpr float FAN_AUTO_ON_TEMP_C = 32.0;
constexpr float TEMP_WARNING_C = 35.0;
