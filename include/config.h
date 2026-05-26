#pragma once

// Network
#define WIFI_SSID "TP-LINK_C5A2"
#define WIFI_PASSWORD "80437178"
#define API_BASE_URL "http://192.168.0.104:3000"

// Device identity
#define DEVICE_ID "esp32-smart-home"
#define ROOM_NAME "Phong khach"
#define FIRMWARE_VERSION "2.0.0"

// Sensor pins
constexpr uint8_t DHT_PIN = 16;
constexpr uint8_t DHT_TYPE = DHT11;
constexpr uint8_t MQ2_ANALOG_PIN = 34;
constexpr uint8_t MQ2_DIGITAL_PIN = 5;
constexpr uint8_t FLAME_DIGITAL_PIN = 35;

// Actuator pins
constexpr uint8_t BUZZER_PIN = 18;
constexpr uint8_t LIGHT_RELAY_PIN = 19;
constexpr uint8_t FAN_RELAY_PIN = 23;

// Set these to true if your relay or buzzer module is active LOW.
constexpr bool BUZZER_ACTIVE_LOW = false;
constexpr bool RELAY_ACTIVE_LOW = false;

// Timing
constexpr unsigned long SENSOR_INTERVAL_MS = 2000;
constexpr unsigned long TELEMETRY_INTERVAL_MS = 3000;
constexpr unsigned long COMMAND_INTERVAL_MS = 2000;
constexpr unsigned long WIFI_RETRY_INTERVAL_MS = 8000;
constexpr unsigned long HTTP_TIMEOUT_MS = 2500;

// Local automation thresholds. Tune MQ2 after warm-up and calibration.
constexpr int GAS_ANALOG_ALERT_LEVEL = 1800;
constexpr float FAN_AUTO_ON_TEMP_C = 32.0;
constexpr float TEMP_WARNING_C = 35.0;
