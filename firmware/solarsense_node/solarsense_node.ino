/*
 * SolarSense – fixed intrusion-detection station (ESP32 DevKit + LEDs + buttons)
 * PFM IoT – Groupe 5 – FSSM Marrakech 2026/2027
 *
 * The station does not move: a phone (IP Webcam app) watches the area and is the
 * camera + light + sound sensor; the PC analyses the video (YOLO) and sends every
 * detection of a person / animal to this ESP32 over MQTT. The ESP32 is the field
 * node that DECIDES (cahier §6 adapted to a fixed station):
 *   rule 1  confirmation: >= 3 detections less than 0.6 s apart (no false alarm on one frame)
 *   rule 2  only when the system is armed          -> event "detect" (the PC then identifies it)
 *   rule 4  nothing seen for 1.5 s                 -> event "clear"
 *   rule 5  Node-RED decides the alarm             -> red LED blinks (alert topic)
 *   rule 6  phone light < 30 % = night             -> "night":true, the PC turns the torch on
 *   + tamper: touching the wire on GPIO 4          -> event "tamper" (+ alarm if armed)
 *
 *   Wiring (all LEDs through 220 Ω to GND, buttons between the pin and GND):
 *     GPIO 27  green LED  "ARMED"    on = armed and watching
 *     GPIO 25  yellow LED "PRESENCE" blinks = something seen, solid = detection confirmed
 *     GPIO 26  red LED    "ALARM"    blinks = alarm
 *     GPIO  2  on-board LED          copy of the red LED
 *     GPIO 32  button "ARM"          press = arm / disarm
 *     GPIO 33  button "ALARM OFF"    press = stop the alarm (the BOOT button does the same)
 *     GPIO  4  touch wire            touching it = "tamper"
 *     GPIO 14  buzzer (optional)     + leg on 14, - leg on GND; siren during the alarm.
 *                                    No buzzer? Nothing to wire: the dashboard beeps instead.
 *
 *   ESP8266 board (NodeMCU) instead of an ESP32 – same behaviour, other pins, no touch sensor:
 *     D1 "armed" LED · D2 "presence" LED · D5 red LED (optional: during an alarm D1 + D2 blink in turn) · D6 buzzer (optional) · D4 on-board LED
 *     D7 button "ARM" (to GND) · FLASH button (D3) = "ALARM OFF"
 *
 * MQTT (root "solarsense", "solarsense-g5" in Wokwi):
 *   publishes  <root>/status  2×/s  {"state","obj","label","zone","armed","alarm","light","sound","night","src"}
 *              <root>/event        {"type":"detect|clear|armed|disarmed|tamper|alarm_off|online|ready", ...}
 *   subscribes <root>/vision (detections + phone sensors), <root>/alert, <root>/cmd
 *
 * Libraries: PubSubClient, ArduinoJson (v7).
 */

#ifdef ESP8266
#include <ESP8266WiFi.h>               // also builds for an ESP8266 (NodeMCU / Wemos D1 mini)
#include <time.h>
#else
#include <WiFi.h>
#endif
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// ---------------------------------------------------------------------------
// Configuration. Defaults = Wokwi simulation. Real board: create secrets.h
// (copy secrets.example.h).
// ---------------------------------------------------------------------------
#if __has_include("secrets.h")
#include "secrets.h"
#endif
#ifndef WIFI_SSID
#define WIFI_SSID "Wokwi-GUEST"
#endif
#ifndef WIFI_PASS
#define WIFI_PASS ""
#endif
#ifndef WIFI_CHANNEL
#define WIFI_CHANNEL 6
#endif
#ifndef MQTT_HOST
#define MQTT_HOST "broker.hivemq.com"   // public test broker (simulation only)
#endif
#ifndef MQTT_PORT
#define MQTT_PORT 1883
#endif
#ifndef MQTT_USER
#define MQTT_USER ""
#endif
#ifndef MQTT_PASS
#define MQTT_PASS ""
#endif
#ifndef MQTT_USE_TLS
#define MQTT_USE_TLS 0
#endif
#ifndef TOPIC_ROOT
#define TOPIC_ROOT "solarsense-g5"      // real setup: "solarsense"
#endif

// ---------------------------------------------------------------------------
// Pins
// ---------------------------------------------------------------------------
#ifdef ESP8266
const int PIN_LED_GREEN  = 5;     // D1
const int PIN_LED_YELLOW = 4;     // D2
const int PIN_LED_RED    = 14;    // D5
const int PIN_LED_BOARD  = 2;     // D4 (on-board LED, lit when LOW)
const int PIN_BTN_ARM    = 13;    // D7
const int PIN_BTN_OFF    = 0;     // D3 = FLASH button on the board
const int PIN_BTN_BOOT   = 0;
const int PIN_BUZZER     = 12;    // D6, optional
const bool BOARD_LED_ON  = LOW;
#else
const int PIN_LED_GREEN  = 27;
const int PIN_LED_YELLOW = 25;
const int PIN_LED_RED    = 26;
const int PIN_LED_BOARD  = 2;
const int PIN_BTN_ARM    = 32;
const int PIN_BTN_OFF    = 33;
const int PIN_BTN_BOOT   = 0;
const int PIN_TOUCH      = 4;     // T0
const int PIN_BUZZER     = 14;    // optional (active or passive buzzer)
const bool BOARD_LED_ON  = HIGH;
#endif

// Alarm also shown on the D1 + D2 LEDs (they blink in turn) – useful with only 2 LEDs.
#ifndef ALARM_ON_ALL_LEDS
#define ALARM_ON_ALL_LEDS 1
#endif

// ---------------------------------------------------------------------------
// Parameters (cahier §6, adapted to a fixed camera)
// ---------------------------------------------------------------------------
const int   CONFIRM_DETECTIONS   = 3;      // rule 1: several consecutive frames
const unsigned long SEEN_GAP_MS  = 600;    // two detections further apart = not consecutive
const unsigned long CLEAR_TIMEOUT_MS = 1500;   // rule 4
const unsigned long ALARM_TIMEOUT_MS = 30000;
const unsigned long STATUS_PERIOD_MS = 500;    // 2 status messages per second
const unsigned long SENSORS_VALID_MS = 5000;   // phone light/sound considered fresh
const int   NIGHT_LIGHT_PCT      = 30;
const float ZONE_EDGE            = 0.17;   // |dx| > 0.17 of the image width = left/right zone

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
enum State { ST_WATCH, ST_DETECTED };

#if MQTT_USE_TLS
WiFiClientSecure net;
#else
WiFiClient net;
#endif
PubSubClient mqtt(net);
String tStatus, tEvent, tVision, tAlert, tCmd;

State state = ST_WATCH;
bool  armed = true;
bool  alarmOn = false;
unsigned long alarmSinceMs = 0;

// last camera detection (from the PC, topic vision)
String label = "";
float camDx = 0;
int   seenCount = 0;
unsigned long lastSeenMs = 0;

// phone sensors (from the PC, topic vision, {"phone":{...}})
int   lightPct = -1;              // -1 = unknown
float soundDb = -1;
unsigned long sensorsMs = 0;

unsigned long lastStatusMs = 0;
int   touchBase = 0;              // 0 = touch sensor disabled
unsigned long lastTamperMs = 0;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
bool night() { return lightPct >= 0 && lightPct < NIGHT_LIGHT_PCT; }
bool seenNow() { return seenCount > 0 && millis() - lastSeenMs < SEEN_GAP_MS; }

// Where the object is in the camera image: left / center / right.
const char *zone() {
  if (camDx < -ZONE_EDGE) return "left";
  if (camDx > ZONE_EDGE) return "right";
  return "center";
}

void publishStatus() {
  bool obj = seenNow();
  JsonDocument doc;
  doc["state"] = state == ST_DETECTED ? "detected" : "watch";
  doc["obj"]   = obj;
  if (obj) {
    doc["label"] = label;
    doc["zone"]  = zone();
  }
  doc["armed"] = armed;
  doc["alarm"] = alarmOn;
  if (lightPct >= 0) doc["light"] = lightPct;
  if (soundDb >= 0) doc["sound"] = roundf(soundDb);
  doc["night"] = night();
  doc["src"]   = "phone";            // tells the PC: detections come from the camera
  char buf[220];
  size_t n = serializeJson(doc, buf);
  mqtt.publish(tStatus.c_str(), (const uint8_t *)buf, n, false);
}

void publishEvent(const char *type, bool withTarget = false) {
  JsonDocument doc;
  doc["type"]  = type;
  if (withTarget) {
    doc["label"] = label;
    doc["zone"]  = zone();
  }
  doc["armed"] = armed;
  doc["night"] = night();
  char buf[180];
  size_t n = serializeJson(doc, buf);
  mqtt.publish(tEvent.c_str(), (const uint8_t *)buf, n, false);
  Serial.printf("[event] %s\n", buf);
}

void startAlarm(const char *why) {
  if (!armed) return;
  alarmOn = true;
  alarmSinceMs = millis();
  Serial.printf("[alarm] ON – %s\n", why);
}

void stopAlarm(const char *why) {
  if (!alarmOn) return;
  alarmOn = false;
  Serial.printf("[alarm] off (%s)\n", why);
}

void setArmed(bool on) {
  armed = on;
  publishEvent(armed ? "armed" : "disarmed");
  if (!armed) {
    stopAlarm("disarmed");
    if (state == ST_DETECTED) {
      publishEvent("clear", true);
      state = ST_WATCH;
    }
  }
}

// ---------------------------------------------------------------------------
// MQTT reception
// ---------------------------------------------------------------------------
void onMessage(char *topic, byte *payload, unsigned int len) {
  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) return;
  String t(topic);

  if (t == tCmd) {
    if (doc["armed"].is<bool>()) setArmed(doc["armed"].as<bool>());
    const char *a = doc["alarm"] | "";
    if (strcmp(a, "off") == 0) stopAlarm("remote command");
  } else if (t == tAlert) {
    const char *level = doc["level"] | "";
    if (strcmp(level, "alarm") == 0) startAlarm(doc["label"] | "?");
  } else if (t == tVision) {
    if (doc["phone"].is<JsonObject>()) {                 // phone sensors
      if (!doc["phone"]["light_pct"].isNull()) lightPct = doc["phone"]["light_pct"].as<int>();
      if (!doc["phone"]["sound_db"].isNull()) soundDb = doc["phone"]["sound_db"].as<float>();
      sensorsMs = millis();
    } else if (!doc["dx"].isNull() && doc["desc"].isNull()) {   // camera detection stream
      unsigned long now = millis();
      seenCount = (now - lastSeenMs < SEEN_GAP_MS) ? seenCount + 1 : 1;
      lastSeenMs = now;
      camDx = doc["dx"].as<float>();
      label = (const char *)(doc["yolo"] | "?");
    }
  }
}

// ---------------------------------------------------------------------------
// Connectivity
// ---------------------------------------------------------------------------
void connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.printf("Wi-Fi: connecting to %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
    digitalWrite(PIN_LED_BOARD, !digitalRead(PIN_LED_BOARD));   // blinking = no Wi-Fi yet
  }
  Serial.printf("\nWi-Fi OK, IP %s\n", WiFi.localIP().toString().c_str());
}

void connectMqtt() {
  static unsigned long lastTry = 0;
  if (mqtt.connected() || millis() - lastTry < 2000) return;
  lastTry = millis();
#ifdef ESP8266
  String id = "solarsense-node-" + String(ESP.getChipId(), HEX);
#else
  String id = "solarsense-node-" + String((uint32_t)ESP.getEfuseMac(), HEX);
#endif
  bool ok = strlen(MQTT_USER) > 0 ? mqtt.connect(id.c_str(), MQTT_USER, MQTT_PASS)
                                  : mqtt.connect(id.c_str());
  if (ok) {
    Serial.printf("MQTT connected to %s:%d (root \"%s\")\n", MQTT_HOST, MQTT_PORT, TOPIC_ROOT);
    mqtt.subscribe(tCmd.c_str());
    mqtt.subscribe(tAlert.c_str());
    mqtt.subscribe(tVision.c_str());
    publishEvent("online");
    publishEvent("ready");
  } else {
    Serial.printf("MQTT failed, rc=%d – retrying\n", mqtt.state());
  }
}

// ---------------------------------------------------------------------------
// Buttons and touch sensor
// ---------------------------------------------------------------------------
// Returns true once per press (falling edge, 40 ms debounce). Pins use INPUT_PULLUP.
bool pressed(int pin, bool &prev, unsigned long &tChange) {
  bool now = digitalRead(pin) == LOW;
  if (now != prev && millis() - tChange > 40) {
    prev = now;
    tChange = millis();
    return now;
  }
  return false;
}

void readInputs() {
  static bool pArm = false, pOff = false, pBoot = false;
  static unsigned long tArm = 0, tOff = 0, tBoot = 0;
  if (pressed(PIN_BTN_ARM, pArm, tArm)) {
    Serial.println("[button] ARM / DISARM");
    setArmed(!armed);
  }
  if (pressed(PIN_BTN_OFF, pOff, tOff) | pressed(PIN_BTN_BOOT, pBoot, tBoot)) {
    Serial.println("[button] ALARM OFF");
    if (alarmOn) publishEvent("alarm_off");
    stopAlarm("button");
  }

  // touch: the value drops when a finger touches the wire (3 readings in a row)
#ifndef ESP8266
  static int below = 0;
  if (touchBase > 0) {
    int v = touchRead(PIN_TOUCH);
    below = (v < touchBase * 0.6) ? below + 1 : 0;
    if (below == 3 && millis() - lastTamperMs > 3000) {
      lastTamperMs = millis();
      Serial.printf("[touch] tamper (value %d, base %d)\n", v, touchBase);
      publishEvent("tamper");
      startAlarm("tamper");
    }
  }
#endif
}

// ---------------------------------------------------------------------------
// Decision (cahier §6): confirm -> detect (if armed) -> clear
// ---------------------------------------------------------------------------
void decide() {
  unsigned long now = millis();
  if (sensorsMs && now - sensorsMs > SENSORS_VALID_MS) { lightPct = -1; soundDb = -1; sensorsMs = 0; }

  if (state == ST_WATCH) {
    if (seenCount >= CONFIRM_DETECTIONS && seenNow() && armed) {        // rules 1 + 2
      publishEvent("detect", true);
      Serial.printf("[detect] %s confirmed (%s zone)\n", label.c_str(), zone());
      state = ST_DETECTED;
    }
  } else if (now - lastSeenMs > CLEAR_TIMEOUT_MS) {                     // rule 4
    publishEvent("clear", true);
    state = ST_WATCH;
    seenCount = 0;
  }
}

void updateLeds() {
  unsigned long now = millis();
  if (alarmOn && now - alarmSinceMs > ALARM_TIMEOUT_MS) stopAlarm("timeout");
  bool fast = (now / 150) % 2, slow = (now / 400) % 2;
  digitalWrite(PIN_LED_RED, alarmOn && fast);
  digitalWrite(PIN_LED_BOARD, (alarmOn && fast) ? BOARD_LED_ON : !BOARD_LED_ON);
#if ALARM_ON_ALL_LEDS
  if (alarmOn) {                       // alarm: the two LEDs blink in turn (no red LED needed)
    digitalWrite(PIN_LED_GREEN, fast);
    digitalWrite(PIN_LED_YELLOW, !fast);
  } else
#endif
  {
    digitalWrite(PIN_LED_YELLOW, state == ST_DETECTED ? HIGH : (seenNow() && slow));
    digitalWrite(PIN_LED_GREEN, armed && !alarmOn);
  }
  updateBuzzer(alarmOn, fast);
}

// Two-tone siren on the optional buzzer, in step with the red LED.
void updateBuzzer(bool on, bool high) {
  static int current = 0;
  int want = on ? (high ? 2200 : 1500) : 0;
  if (want == current) return;
  current = want;
  if (want) tone(PIN_BUZZER, want); else noTone(PIN_BUZZER);
}

// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  for (int p : {PIN_LED_GREEN, PIN_LED_YELLOW, PIN_LED_RED, PIN_LED_BOARD}) pinMode(p, OUTPUT);
  for (int p : {PIN_BTN_ARM, PIN_BTN_OFF, PIN_BTN_BOOT}) pinMode(p, INPUT_PULLUP);

  // touch baseline (nothing touching). A very low value means no touch support
  // (e.g. in the Wokwi simulator): the touch sensor is then disabled.
#ifndef ESP8266
  long sum = 0;
  for (int i = 0; i < 16; i++) { sum += touchRead(PIN_TOUCH); delay(5); }
  touchBase = sum / 16;
  if (touchBase < 15) touchBase = 0;
  Serial.printf("Touch sensor: %s (base %ld)\n", touchBase ? "enabled" : "disabled", sum / 16);
#endif

  String root = TOPIC_ROOT;
  tStatus = root + "/status";
  tEvent = root + "/event";
  tVision = root + "/vision";
  tAlert = root + "/alert";
  tCmd = root + "/cmd";

  // LED test at start-up: green, yellow, red
  for (int p : {PIN_LED_GREEN, PIN_LED_YELLOW, PIN_LED_RED}) { digitalWrite(p, HIGH); delay(250); digitalWrite(p, LOW); }
  tone(PIN_BUZZER, 2000, 120);      // short beep at start-up (if a buzzer is wired)

  connectWifi();
#if MQTT_USE_TLS
#ifdef ESP8266
  // BearSSL checks the certificate dates, so it needs the time: NTP over the hotspot,
  // or the build date if there is no internet.
  static BearSSL::X509List ca(MQTT_CA_CERT);
  net.setTrustAnchors(&ca);
  configTime(0, 0, "pool.ntp.org", "time.google.com");
  for (int i = 0; i < 40 && time(nullptr) < 1700000000; i++) delay(250);
  if (time(nullptr) < 1700000000) {
    struct tm b = {};
    strptime(__DATE__, "%b %d %Y", &b);
    net.setX509Time(mktime(&b));
    Serial.println("No NTP time: using the build date for TLS");
  }
#else
  net.setCACert(MQTT_CA_CERT);
#endif
#endif
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(15);
  Serial.println("SolarSense detection station starting");
}

void loop() {
  connectWifi();
  connectMqtt();
  mqtt.loop();
  readInputs();
  decide();

  unsigned long now = millis();
  if (now - lastStatusMs >= STATUS_PERIOD_MS) {
    lastStatusMs = now;
    if (mqtt.connected()) publishStatus();
  }
  updateLeds();
}
