/*
  Cognitive Load Monitoring System - ESP32 firmware
  Reads GSR, LM35 temperature and pulse (BPM) sensors and
  uploads the values to Firebase Realtime Database every 5 seconds.

  Wi-Fi and Firebase settings live in secrets.h
  (copy secrets.example.h to secrets.h and fill it in).
*/

#include <WiFi.h>
#include <FirebaseESP32.h>
#include <Wire.h>
#include <PulseSensorPlayground.h>

#include "secrets.h"

// ================== WiFi ==================
const char* ssid     = WIFI_SSID;
const char* password = WIFI_PASSWORD;

// ================== Firebase ==================
FirebaseData   fbdo;
FirebaseConfig config;
FirebaseAuth   auth;

// ================== Sensor Pins ==================
const int GSR_PIN   = 34;   // Grove GSR P4 (SIG)
const int LM35_PIN  = 35;   // LM35 (after voltage divider)
const int PULSE_PIN = 32;   // BPM / PulseSensor

// ================== BPM Sensor ==================
PulseSensorPlayground pulseSensor;
const int THRESHOLD = 550;

// ================== Timer ==================
unsigned long lastSendTime = 0;
const unsigned long sendInterval = 5000;   // every 5 seconds

// ================== SETUP ==================
void setup() {
  Serial.begin(115200);
  delay(300);

  // ---- WiFi ----
  WiFi.begin(ssid, password);
  Serial.print("Connecting WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    delay(200);
  }
  Serial.println();
  Serial.println("WiFi Connected");
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());

  // ---- BPM Sensor ----
  pulseSensor.analogInput(PULSE_PIN);
  pulseSensor.setThreshold(THRESHOLD);
  if (!pulseSensor.begin()) {
    Serial.println("BPM Sensor failed! Check wiring.");
    while (1) delay(1000);
  }
  Serial.println("BPM Sensor Ready");

  // ---- ADC ----
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);

  // ---- Firebase ----
  config.host = FIREBASE_HOST;
  config.signer.tokens.legacy_token = FIREBASE_AUTH;

  Firebase.begin(&config, &auth);
  Firebase.reconnectWiFi(true);

  Serial.println("Firebase Ready");
}

// ================== LOOP ==================
void loop() {
  // ---- BPM ----
  int myBPM = pulseSensor.getBeatsPerMinute();
  pulseSensor.sawStartOfBeat();

  // ---- GSR ----
  long gsrSum = 0;
  for (int i = 0; i < 10; i++) {
    gsrSum += analogRead(GSR_PIN);
    delay(3);
  }
  int gsrValue = gsrSum / 10;

  // ---- LM35 ----
  int adcLM35 = analogRead(LM35_PIN);
  float voltage = adcLM35 * (3.3 / 4095.0);
  // Reverse voltage divider (R1=10k, R2=20k)
  voltage = voltage * ((10.0 + 20.0) / 20.0);
  float tempC = voltage * 100.0;   // 10mV per degree C

  // ---- Serial Print ----
  Serial.print("GSR: ");
  Serial.print(gsrValue);
  Serial.print(" | Temp: ");
  Serial.print(tempC, 2);
  Serial.print(" C | BPM: ");
  Serial.println(myBPM);

  // ---- Send to Firebase every 5 seconds ----
  unsigned long now = millis();
  if (now - lastSendTime >= sendInterval) {
    lastSendTime = now;

    Firebase.setInt(fbdo,   "/sensor_data/gsr",         gsrValue);
    Firebase.setFloat(fbdo, "/sensor_data/temperature", tempC);
    Firebase.setInt(fbdo,   "/sensor_data/bpm",         myBPM);

    if (fbdo.httpCode() == FIREBASE_ERROR_HTTP_CODE_OK) {
      Serial.println("-> Data sent to Firebase.");
    } else {
      Serial.print("-> Firebase Error: ");
      Serial.println(fbdo.errorReason());
    }
  }

  delay(30);
}
