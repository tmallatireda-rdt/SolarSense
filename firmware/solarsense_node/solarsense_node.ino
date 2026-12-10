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
 *   + HC-SR04 tripwire: something comes closer than the learned background for 0.5 s
 *                                                  -> event "intrusion" (+ alarm if armed)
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
 *     D1 green "armed" LED · D2 yellow "presence" LED · RX red "alarm" LED · D4 on-board LED
 *     Passive buzzer BETWEEN D8 and D5 ("push-pull": the two pins switch in opposite directions,
 *     the buzzer gets +3.3 V / -3.3 V = twice the swing of one pin against GND = much louder).
 *     RX is used as an output: the serial port only transmits (logs still work, uploads too).
 *     D7 button "ARM" (to GND) · FLASH button (D3) = "ALARM OFF"
 *     HC-SR04: VCC -> VIN (5 V) · GND -> G · TRIG -> D0 · ECHO -> D6 through a divider
 *              (ECHO -> 470 Ω -> D6, D6 -> 1 kΩ -> GND: 5 V becomes 3.4 V)
 *   ESP32: HC-SR04 TRIG GPIO 18, ECHO GPIO 19 (same divider: the ESP32 is not 5 V tolerant).
 *   No HC-SR04 wired? Nothing to change: with no echo the tripwire stays off.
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
#include <core_esp8266_waveform.h>   // phase-locked waveforms (push-pull buzzer)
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
const int PIN_LED_RED    = 3;     // RX (serial is TX-only on the ESP8266)
const int PIN_LED_BOARD  = 2;     // D4 (on-board LED, lit when LOW)
const int PIN_BTN_ARM    = 13;    // D7
const int PIN_BTN_OFF    = 0;     // D3 = FLASH button on the board
const int PIN_BTN_BOOT   = 0;
const int PIN_BUZZER     = 15;    // D8 \ passive buzzer between these two pins (push-pull)
const int PIN_BUZZER2    = 14;    // D5 /
const int PIN_TRIG       = 16;    // D0  HC-SR04 TRIG
const int PIN_ECHO       = 12;    // D6  HC-SR04 ECHO (through the divider)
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
const int PIN_BUZZER2    = -1;    // ESP32: buzzer between GPIO 14 and GND
const int PIN_TRIG       = 18;    // HC-SR04 TRIG
const int PIN_ECHO       = 19;    // HC-SR04 ECHO (through the divider)
const bool BOARD_LED_ON  = HIGH;
#endif

// Alarm also shown on the D1 + D2 LEDs (they blink in turn) – only useful without a red LED.
#ifndef ALARM_ON_ALL_LEDS
#define ALARM_ON_ALL_LEDS 0
#endif

// ---------------------------------------------------------------------------
// Parameters (cahier §6, adapted to a fixed camera)
// ---------------------------------------------------------------------------
const int   CONFIRM_DETECTIONS   = 7;      // rule 1: ~1.3 s of consecutive detections (5 per second)
const unsigned long SEEN_GAP_MS  = 1000;   // tolerates one missed frame; further apart = not consecutive
const unsigned long CLEAR_TIMEOUT_MS = 1500;   // rule 4
const unsigned long ALARM_TIMEOUT_MS = 0;       // 0 = the alarm keeps flashing until stopped by hand
const unsigned long SIREN_MS = 15000;          // the siren sounds 15 s per alarm (the red LED keeps flashing)
const unsigned long ALARM_SNOOZE_MS  = 60000;   // after a stop by hand, ignore new alarms for 60 s
const unsigned long STATUS_PERIOD_MS = 500;    // 2 status messages per second
const unsigned long SENSORS_VALID_MS = 5000;   // phone light/sound considered fresh
const int   NIGHT_LIGHT_PCT      = 30;
const float ZONE_EDGE            = 0.17;   // |dx| > 0.17 of the image width = left/right zone

// HC-SR04 tripwire. At start-up the station measures the empty scene (wall, door...).
// Something closer than min(ULTRA_TRIP_CM, background - ULTRA_MARGIN_CM) for
// ULTRA_CONFIRM readings in a row = intrusion.
const unsigned long ULTRA_PERIOD_MS = 100;    // 10 measurements per second
const float ULTRA_TRIP_CM          = 80;      // never further than this
const float ULTRA_MARGIN_CM        = 20;      // at least this much closer than the background
const int   ULTRA_CONFIRM          = 5;       // 0.5 s in a row
const unsigned long ULTRA_REARM_MS = 5000;    // at most one intrusion event every 5 s
const float NO_ECHO_CM             = 400;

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

// HC-SR04
float distCm = NO_ECHO_CM;        // last measurement (NO_ECHO_CM = nothing in range)
float tripCm = 0;                 // 0 = tripwire disabled
int   ultraNear = 0;              // consecutive "too close" readings
bool  ultraOn = false;            // something is in front of the sensor right now
unsigned long lastUltraMs = 0, lastIntrusionMs = 0;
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
  if (distCm < NO_ECHO_CM) doc["dist"] = roundf(distCm);
  doc["near"]  = ultraOn;
  char buf[260];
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

unsigned long snoozeUntilMs = 0;

void startAlarm(const char *why) {
  if (!armed) return;
  if (snoozeUntilMs && (long)(millis() - snoozeUntilMs) < 0) {
    Serial.printf("[alarm] ignored (%s): stopped by hand less than %lu s ago\n", why, ALARM_SNOOZE_MS / 1000);
    return;
  }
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
#if MQTT_USE_TLS && defined(ESP8266)
  // NTP keeps retrying in the background: as soon as the real time is known, use it for the
  // certificate check (the build-date fallback can be earlier than a freshly issued certificate).
  if (time(nullptr) > 1700000000) net.setX509Time(time(nullptr));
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
#if MQTT_USE_TLS && defined(ESP8266)
    char err[80];
    if (net.getLastSSLError(err, sizeof err)) Serial.printf("  TLS: %s\n", err);
#endif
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
    if (alarmOn) {                       // during an alarm the button stops it (station stays armed)
      Serial.println("[button] ALARM OFF");
      publishEvent("alarm_off");
      stopAlarm("button");
      snoozeUntilMs = millis() + ALARM_SNOOZE_MS;
    } else {
      Serial.println("[button] ARM / DISARM");
      setArmed(!armed);
    }
  }
  if (pressed(PIN_BTN_OFF, pOff, tOff) | pressed(PIN_BTN_BOOT, pBoot, tBoot)) {
    Serial.println("[button] ALARM OFF");
    if (alarmOn) {
      publishEvent("alarm_off");
      snoozeUntilMs = millis() + ALARM_SNOOZE_MS;
    }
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
// HC-SR04: one measurement, in cm (NO_ECHO_CM if nothing within 4 m / no sensor)
// ---------------------------------------------------------------------------
float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(3);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000UL);   // 25 ms ≈ 4 m
  if (us == 0) return NO_ECHO_CM;
  float cm = us * 0.0343f / 2.0f;
  return (cm < 2 || cm > NO_ECHO_CM) ? NO_ECHO_CM : cm;
}

// Learn the empty scene: median of 7 readings.
void calibrateUltrasonic() {
  float v[7];
  for (int i = 0; i < 7; i++) { v[i] = readDistanceCm(); delay(60); }
  for (int i = 1; i < 7; i++) for (int j = i; j > 0 && v[j] < v[j - 1]; j--) { float t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  float bg = v[3];
  tripCm = min(ULTRA_TRIP_CM, bg - ULTRA_MARGIN_CM);
  if (bg >= NO_ECHO_CM) tripCm = ULTRA_TRIP_CM;            // open space (or no sensor wired)
  if (tripCm < 10) tripCm = 0;                             // background too close: tripwire off
  Serial.printf("HC-SR04: background %.0f cm -> %s", bg, tripCm ? "intrusion closer than " : "tripwire disabled");
  if (tripCm) Serial.printf("%.0f cm", tripCm);
  Serial.println();
}

void checkUltrasonic() {
  unsigned long now = millis();
  if (now - lastUltraMs < ULTRA_PERIOD_MS) return;
  lastUltraMs = now;
  distCm = readDistanceCm();
  static unsigned long lastPrintMs = 0;
  if (now - lastPrintMs > 3000) {             // distance in the log every 3 s (400 = no echo)
    lastPrintMs = now;
    Serial.printf("[ultrasonic] %.0f cm\n", distCm);
  }
  bool close = tripCm > 0 && distCm < tripCm;
  ultraNear = close ? ultraNear + 1 : 0;
  ultraOn = ultraNear >= ULTRA_CONFIRM;
  if (ultraNear == ULTRA_CONFIRM && now - lastIntrusionMs > ULTRA_REARM_MS) {
    lastIntrusionMs = now;
    Serial.printf("[ultrasonic] something at %.0f cm\n", distCm);
    JsonDocument doc;
    doc["type"]  = "intrusion";
    doc["label"] = "ultrasonic";
    doc["dist"]  = roundf(distCm);
    doc["armed"] = armed;
    doc["night"] = night();
    char buf[160];
    size_t n = serializeJson(doc, buf);
    mqtt.publish(tEvent.c_str(), (const uint8_t *)buf, n, false);
    startAlarm("ultrasonic");
  }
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
  if (ALARM_TIMEOUT_MS && alarmOn && now - alarmSinceMs > ALARM_TIMEOUT_MS) stopAlarm("timeout");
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
    digitalWrite(PIN_LED_YELLOW, state == ST_DETECTED || seenNow() || ultraOn);   // steady: only an alarm flashes
    digitalWrite(PIN_LED_GREEN, armed && !alarmOn);
  }
  updateBuzzer(alarmOn && now - alarmSinceMs < SIREN_MS, fast);
}

// Buzzer. ESP8266: push-pull between D8 and D5 – the second pin plays the same note half a period
// later (phase-locked waveform generator), so the two pins are always opposite.
const int SIREN_HZ_HIGH = 3000, SIREN_HZ_LOW = 2200;   // small passive buzzers are loudest around 2.5–4 kHz

void buzz(int hz) {
#ifdef ESP8266
  stopWaveform(PIN_BUZZER); stopWaveform(PIN_BUZZER2);
  digitalWrite(PIN_BUZZER, LOW); digitalWrite(PIN_BUZZER2, LOW);
  if (hz <= 0) return;
  uint32_t half = 500000UL / hz;
  startWaveform(PIN_BUZZER, half, half);
  startWaveform(PIN_BUZZER2, half, half, 0, PIN_BUZZER, half);   // same note, opposite phase
#else
  if (hz > 0) tone(PIN_BUZZER, hz); else noTone(PIN_BUZZER);
#endif
}

// Two-tone siren during the alarm, in step with the red LED.
void updateBuzzer(bool on, bool high) {
  static int current = 0;
  int want = on ? (high ? SIREN_HZ_HIGH : SIREN_HZ_LOW) : 0;
  if (want == current) return;
  current = want;
  buzz(want);
}

// ---------------------------------------------------------------------------
void setup() {
#ifdef ESP8266
  Serial.begin(115200, SERIAL_8N1, SERIAL_TX_ONLY);   // RX pin = red LED
  enablePhaseLockedWaveform();                        // lets the buzzer's 2 pins stay in opposite phase
  pinMode(PIN_BUZZER2, OUTPUT);
#else
  Serial.begin(115200);
#endif
  pinMode(PIN_BUZZER, OUTPUT);
  for (int p : {PIN_LED_GREEN, PIN_LED_YELLOW, PIN_LED_RED, PIN_LED_BOARD}) pinMode(p, OUTPUT);
  for (int p : {PIN_BTN_ARM, PIN_BTN_OFF, PIN_BTN_BOOT}) pinMode(p, INPUT_PULLUP);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);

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
  buzz(SIREN_HZ_HIGH); delay(150); buzz(0);   // short beep at start-up
  calibrateUltrasonic();            // keep the area in front of the sensor empty at start-up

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
    // build date AND time (not midnight): a certificate issued earlier the same day must
    // already count as valid. Reflash after re-issuing the broker certificate.
    strptime(__DATE__ " " __TIME__, "%b %d %Y %H:%M:%S", &b);
    net.setX509Time(mktime(&b));
    Serial.println("No NTP time: using the build time for TLS");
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
  checkUltrasonic();
  decide();

  unsigned long now = millis();
  if (now - lastStatusMs >= STATUS_PERIOD_MS) {
    lastStatusMs = now;
    if (mqtt.connected()) publishStatus();
  }
  updateLeds();
}
