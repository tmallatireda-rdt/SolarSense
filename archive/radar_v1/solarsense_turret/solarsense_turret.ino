/*
 * SolarSense – radar turret firmware (ESP32 DevKit)
 * PFM IoT – Groupe 5 – FSSM Marrakech 2026/2027
 *
 * Same sketch for the real board and for the Wokwi simulation.
 *   - Wokwi (default): Wi-Fi "Wokwi-GUEST", public broker, plain MQTT 1883.
 *   - Real board: create secrets.h (see secrets.example.h) -> your Wi-Fi,
 *     your Mosquitto broker over TLS (8883) with a username/password.
 *
 * Behaviour (cahier des charges §2 and §6):
 *   PATROL : servo sweeps 15°..165°; the first two sweeps build a reference
 *            map ref[angle]. Then, if |d - ref| > 20 cm and d < 250 cm,
 *            the angle is measured a 2nd time (confirmation, avoids false
 *            alarms). Confirmed -> "detect" event.
 *   LOCK   : only if armed. Turret stops and turns to the object -> "lock".
 *   TRACK  : local scan ±10° around the target, re-centres on the closest
 *            deviating echo; fine correction with the camera offset "dx"
 *            published by the vision service.
 *   LOST   : nothing within ±25° for 1.5 s, or d > 250 cm -> "lost",
 *            back to PATROL.
 *   ALARM  : Node-RED publishes {"level":"alarm"} on <root>/alert
 *            -> buzzer + blinking red LED until {"alarm":"off"} or timeout.
 *
 * Libraries: PubSubClient, ArduinoJson (v7), ESP32Servo.
 */

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <ESP32Servo.h>

// ---------------------------------------------------------------------------
// Configuration. Defaults = Wokwi simulation. Override in secrets.h.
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
#define WIFI_CHANNEL 6                  // Wokwi-GUEST is on channel 6 (faster connect); real Wi-Fi: 0 = any
#endif
#ifndef MQTT_HOST
#define MQTT_HOST "broker.hivemq.com"   // public test broker (simulation only)
#endif
#ifndef MQTT_PORT
#define MQTT_PORT 1883
#endif
#ifndef MQTT_USER
#define MQTT_USER ""                    // empty = no authentication
#endif
#ifndef MQTT_PASS
#define MQTT_PASS ""
#endif
#ifndef MQTT_USE_TLS
#define MQTT_USE_TLS 0                  // 1 = WiFiClientSecure + MQTT_CA_CERT
#endif
#ifndef TOPIC_ROOT
#define TOPIC_ROOT "solarsense-g5"      // real setup: "solarsense"
#endif
#ifndef BUZZER_PASSIVE
#define BUZZER_PASSIVE 1                // Wokwi buzzer needs a tone; real active buzzer: 0
#endif
#ifndef LDR_BRIGHT_IS_LOW
#define LDR_BRIGHT_IS_LOW 1             // Wokwi LDR module: more light = lower ADC value
#endif
#ifndef CAM_DX_SIGN
#define CAM_DX_SIGN 1                   // flip to -1 if the camera correction goes the wrong way
#endif

// ---------------------------------------------------------------------------
// Pins (ESP32 DevKit)
// ---------------------------------------------------------------------------
const int PIN_TRIG      = 5;
const int PIN_ECHO      = 18;
const int PIN_SERVO     = 13;
const int PIN_BUZZER    = 25;
const int PIN_LED_RED   = 26;
const int PIN_LED_GREEN = 27;
const int PIN_LDR       = 34;   // ADC1 only (ADC2 is unusable with Wi-Fi)

// ---------------------------------------------------------------------------
// Algorithm parameters (cahier des charges §6)
// ---------------------------------------------------------------------------
const int   ANGLE_MIN        = 15;
const int   ANGLE_MAX        = 165;
const int   ANGLE_STEP       = 3;      // patrol step (°)
const int   N_ANGLES         = (ANGLE_MAX - ANGLE_MIN) / ANGLE_STEP + 1;
const float DETECT_DELTA_CM  = 20.0;   // |d - ref| threshold
const float MAX_RANGE_CM     = 250.0;  // useful range of the HC-SR04P
const float NO_ECHO_CM       = 400.0;  // value used when there is no echo
const int   TRACK_HALF_SPAN  = 10;     // local scan ±10°
const int   LOST_HALF_SPAN   = 25;     // search window ±25° before giving up
const int   TRACK_STEP       = 5;
const unsigned long LOST_TIMEOUT_MS  = 1500;
const unsigned long STEP_PERIOD_MS   = 35;   // servo settle + one ping
const unsigned long ALARM_TIMEOUT_MS = 30000;
const unsigned long DX_VALID_MS      = 600;  // camera offset considered fresh
const float CAM_FOV_DEG      = 60.0;   // OV2640 horizontal field of view (approx.)
const int   NIGHT_LIGHT_PCT  = 30;     // below this the scene is "dark"
const int   REF_SWEEPS       = 2;      // sweeps used to build the reference map

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
enum Mode { MODE_CALIBRATE, MODE_PATROL, MODE_TRACK };
const char *modeName(Mode m) {
  switch (m) {
    case MODE_CALIBRATE: return "calib";
    case MODE_PATROL:    return "patrol";
    case MODE_TRACK:     return "track";
  }
  return "?";
}

Servo turret;
#if MQTT_USE_TLS
WiFiClientSecure net;
#else
WiFiClient net;
#endif
PubSubClient mqtt(net);

String tRadar, tEvent, tVision, tAlert, tCmd;

float ref[N_ANGLES];           // reference distance for each patrol angle
Mode  mode = MODE_CALIBRATE;
bool  armed = true;
int   angle = ANGLE_MIN;       // current servo angle
int   dir = 1;                 // sweep direction
int   calibSweeps = 0;

float targetAngle = 90;        // tracking target
float targetDist = 0;
unsigned long lastSeenMs = 0;
int   scanOffset = 0;          // current position inside the local scan
int   scanSpan = TRACK_HALF_SPAN;
float bestDist = NO_ECHO_CM;
int   bestAngle = -1;

float camDx = 0;               // last horizontal offset from YOLO (-0.5..0.5)
unsigned long camDxMs = 0;

bool  alarmOn = false;
unsigned long alarmSinceMs = 0;

unsigned long lastStepMs = 0;
int   lightPct = 100;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
int angleIndex(int a) {
  int i = (constrain(a, ANGLE_MIN, ANGLE_MAX) - ANGLE_MIN + ANGLE_STEP / 2) / ANGLE_STEP;
  return constrain(i, 0, N_ANGLES - 1);
}

// One HC-SR04 ping, in cm. NO_ECHO_CM when nothing answers.
float measureCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000UL);   // 25 ms ≈ 4 m
  if (us == 0) return NO_ECHO_CM;
  float cm = us * 0.0343f / 2.0f;
  return (cm < 2 || cm > NO_ECHO_CM) ? NO_ECHO_CM : cm;
}

// True if the distance at angle a is a "new object" compared to the map.
bool deviates(int a, float d) {
  return d < MAX_RANGE_CM && fabsf(d - ref[angleIndex(a)]) > DETECT_DELTA_CM;
}

int readLightPct() {
  int raw = analogRead(PIN_LDR);              // 0..4095
  int pct = map(raw, 0, 4095, 0, 100);
  return LDR_BRIGHT_IS_LOW ? 100 - pct : pct;
}

void moveServo(int a) {
  angle = constrain(a, ANGLE_MIN, ANGLE_MAX);
  turret.write(angle);
}

#if BUZZER_PASSIVE
ESP32PWM buzzerPwm;            // own LEDC timer, so the servo frequency is untouched
#endif
bool buzzerState = false;

void buzzer(bool on) {
  if (on == buzzerState) return;   // only touch the hardware on a change
  buzzerState = on;
#if BUZZER_PASSIVE
  buzzerPwm.writeScaled(on ? 0.5 : 0.0);   // 50 % duty square wave = audible tone
#else
  digitalWrite(PIN_BUZZER, on ? HIGH : LOW);
#endif
}

// ---------------------------------------------------------------------------
// MQTT publishing
// ---------------------------------------------------------------------------
void publishRadar(float d, bool obj) {
  JsonDocument doc;
  doc["angle"] = angle;
  doc["dist"]  = (int)roundf(d);
  doc["mode"]  = modeName(mode);
  doc["obj"]   = obj;
  doc["armed"] = armed;
  doc["light"] = lightPct;
  doc["alarm"] = alarmOn;
  char buf[160];
  size_t n = serializeJson(doc, buf);
  mqtt.publish(tRadar.c_str(), (const uint8_t *)buf, n, false);
}

void publishEvent(const char *type, float a, float d) {
  JsonDocument doc;
  doc["type"]  = type;
  doc["angle"] = (int)roundf(a);
  doc["dist"]  = (int)roundf(d);
  doc["armed"] = armed;
  doc["night"] = lightPct < NIGHT_LIGHT_PCT;
  char buf[160];
  size_t n = serializeJson(doc, buf);
  mqtt.publish(tEvent.c_str(), (const uint8_t *)buf, n, false);
  Serial.printf("[event] %s\n", buf);
}

// ---------------------------------------------------------------------------
// State transitions
// ---------------------------------------------------------------------------
void startPatrol() {
  mode = MODE_PATROL;
  dir = (angle >= 90) ? -1 : 1;
}

void startTrack(int a, float d) {
  mode = MODE_TRACK;
  targetAngle = a;
  targetDist = d;
  lastSeenMs = millis();
  scanSpan = TRACK_HALF_SPAN;
  scanOffset = -scanSpan;
  bestDist = NO_ECHO_CM;
  bestAngle = -1;
  camDxMs = 0;
  moveServo(a - scanSpan);               // start the first local scan
  publishEvent("lock", a, d);
}

void loseTarget() {
  publishEvent("lost", targetAngle, targetDist);
  startPatrol();
}

void stopAlarm(const char *why) {
  if (!alarmOn) return;
  alarmOn = false;
  buzzer(false);
  Serial.printf("[alarm] off (%s)\n", why);
}

// ---------------------------------------------------------------------------
// MQTT reception: commands, alerts, camera offset
// ---------------------------------------------------------------------------
void onMessage(char *topic, byte *payload, unsigned int len) {
  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) return;   // ignore malformed JSON
  String t(topic);

  if (t == tCmd) {
    if (doc["armed"].is<bool>()) {
      armed = doc["armed"].as<bool>();
      publishEvent(armed ? "armed" : "disarmed", angle, 0);
      if (!armed) {
        stopAlarm("disarmed");
        if (mode == MODE_TRACK) loseTarget();
      }
    }
    const char *alarmCmd = doc["alarm"] | "";
    if (strcmp(alarmCmd, "off") == 0) stopAlarm("remote command");
    if (doc["recalibrate"].is<bool>() && doc["recalibrate"].as<bool>()) {
      mode = MODE_CALIBRATE;
      calibSweeps = 0;
      for (int i = 0; i < N_ANGLES; i++) ref[i] = 0;
    }
  } else if (t == tAlert) {
    const char *level = doc["level"] | "";
    if (strcmp(level, "alarm") == 0 && armed) {
      alarmOn = true;
      alarmSinceMs = millis();
      Serial.printf("[alarm] ON – %s\n", (const char *)(doc["label"] | "?"));
    }
  } else if (t == tVision) {
    if (!doc["dx"].isNull()) {
      camDx = doc["dx"].as<float>();
      camDxMs = millis();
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
  }
  Serial.printf("\nWi-Fi OK, IP %s\n", WiFi.localIP().toString().c_str());
}

void connectMqtt() {
  static unsigned long lastTry = 0;
  if (mqtt.connected() || millis() - lastTry < 2000) return;
  lastTry = millis();
  String id = "solarsense-esp32-" + String((uint32_t)ESP.getEfuseMac(), HEX);
  bool ok = strlen(MQTT_USER) > 0
              ? mqtt.connect(id.c_str(), MQTT_USER, MQTT_PASS)
              : mqtt.connect(id.c_str());
  if (ok) {
    Serial.printf("MQTT connected to %s:%d (root \"%s\")\n", MQTT_HOST, MQTT_PORT, TOPIC_ROOT);
    mqtt.subscribe(tCmd.c_str());
    mqtt.subscribe(tAlert.c_str());
    mqtt.subscribe(tVision.c_str());
    publishEvent("online", angle, 0);
  } else {
    Serial.printf("MQTT failed, rc=%d – retrying\n", mqtt.state());
  }
}

// ---------------------------------------------------------------------------
// One step of each mode (called every STEP_PERIOD_MS)
// ---------------------------------------------------------------------------
void stepCalibrate() {
  float d = measureCm();
  int i = angleIndex(angle);
  // keep the closest value seen: static objects are part of the background
  ref[i] = (calibSweeps == 0) ? d : min(ref[i], d);
  publishRadar(d, false);

  int next = angle + dir * ANGLE_STEP;
  if (next > ANGLE_MAX || next < ANGLE_MIN) {
    dir = -dir;
    if (++calibSweeps >= REF_SWEEPS) {
      Serial.println("Reference map ready – patrolling");
      publishEvent("ready", angle, 0);
      startPatrol();
      return;
    }
    next = angle + dir * ANGLE_STEP;
  }
  moveServo(next);
}

void stepPatrol() {
  float d = measureCm();
  bool obj = false;
  if (deviates(angle, d)) {
    delay(15);
    float d2 = measureCm();                 // rule 1: confirmation on 2 readings
    if (deviates(angle, d2)) {
      obj = true;
      d = (d + d2) / 2;
    }
  }
  publishRadar(d, obj);

  if (obj) {
    if (armed) {                            // rule 2: lock only if armed
      publishEvent("detect", angle, d);
      startTrack(angle, d);
      return;
    }
    // disarmed: keep sweeping, the dashboard just shows the blip
  }
  int next = angle + dir * ANGLE_STEP;
  if (next > ANGLE_MAX || next < ANGLE_MIN) {
    dir = -dir;
    next = angle + dir * ANGLE_STEP;
  }
  moveServo(next);
}

void stepTrack() {
  float d = measureCm();
  bool hit = deviates(angle, d);
  if (hit && d < bestDist) {
    bestDist = d;
    bestAngle = angle;
  }
  publishRadar(d, hit);

  scanOffset += TRACK_STEP;
  if (scanOffset > scanSpan) {
    // local scan finished: re-centre on the closest deviating echo (rule 3)
    unsigned long now = millis();
    if (bestAngle >= 0) {
      targetAngle = 0.6f * bestAngle + 0.4f * targetAngle;
      targetDist = bestDist;
      lastSeenMs = now;
      scanSpan = TRACK_HALF_SPAN;
    } else {
      scanSpan = LOST_HALF_SPAN;            // widen the search before giving up
    }
    // camera fine correction: YOLO box offset converted to degrees
    if (camDxMs && now - camDxMs < DX_VALID_MS) {
      // dx = -0.5..0.5 of the frame width -> ±FOV/2; 0.8 damps overshoot
      targetAngle -= CAM_DX_SIGN * camDx * CAM_FOV_DEG * 0.8f;
      camDxMs = 0;                          // use each correction once
    }
    targetAngle = constrain(targetAngle, (float)ANGLE_MIN, (float)ANGLE_MAX);

    // rule 4: nothing for 1.5 s, or target beyond the useful range
    if (now - lastSeenMs > LOST_TIMEOUT_MS || targetDist > MAX_RANGE_CM) {
      loseTarget();
      return;
    }
    scanOffset = -scanSpan;
    bestDist = NO_ECHO_CM;
    bestAngle = -1;
  }
  moveServo((int)roundf(targetAngle) + scanOffset);
}

// ---------------------------------------------------------------------------
// LEDs and buzzer
// ---------------------------------------------------------------------------
void updateOutputs() {
  unsigned long now = millis();
  if (alarmOn && now - alarmSinceMs > ALARM_TIMEOUT_MS) stopAlarm("timeout");

  bool blink = (now / 150) % 2;
  if (alarmOn) {
    digitalWrite(PIN_LED_RED, blink);
    buzzer(blink);
    digitalWrite(PIN_LED_GREEN, LOW);
  } else {
    digitalWrite(PIN_LED_RED, mode == MODE_TRACK);          // solid red = locked
    digitalWrite(PIN_LED_GREEN, armed && mode != MODE_TRACK); // green = armed, watching
  }
}

// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_LED_GREEN, OUTPUT);
  analogReadResolution(12);

  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);
#if BUZZER_PASSIVE
  buzzerPwm.attachPin(PIN_BUZZER, 2200, 10);
  buzzerPwm.writeScaled(0.0);
#else
  pinMode(PIN_BUZZER, OUTPUT);
#endif

  turret.setPeriodHertz(50);
  turret.attach(PIN_SERVO, 500, 2400);
  moveServo(ANGLE_MIN);

  String root = TOPIC_ROOT;
  tRadar  = root + "/radar";
  tEvent  = root + "/event";
  tVision = root + "/vision";
  tAlert  = root + "/alert";
  tCmd    = root + "/cmd";

  connectWifi();
#if MQTT_USE_TLS
  net.setCACert(MQTT_CA_CERT);
#endif
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(15);
  Serial.println("SolarSense turret starting – building reference map");
}

void loop() {
  connectWifi();
  connectMqtt();
  mqtt.loop();

  unsigned long now = millis();
  if (now - lastStepMs >= STEP_PERIOD_MS) {
    lastStepMs = now;
    lightPct = readLightPct();
    switch (mode) {
      case MODE_CALIBRATE: stepCalibrate(); break;
      case MODE_PATROL:    stepPatrol();    break;
      case MODE_TRACK:     stepTrack();     break;
    }
  }
  updateOutputs();
}
