/*
 * SolarSense – hardware test (ESP8266 NodeMCU), same wiring as firmware/solarsense_node:
 *   HC-SR04 VCC -> VIN (5 V) · GND -> G · TRIG -> D0 · ECHO -> 1 kΩ -> D6
 *   LEDs: green D1 · yellow D2 · red RX (GPIO3)       Buzzer: between D8 (+, via 100 Ω) and D5 (push-pull)
 *
 * 1. Start-up self-test: green, yellow, red one after the other, then all three, then 3 beeps.
 *    Press the FLASH key at any time to run it again.
 * 2. Then the LEDs follow the distance:  > 150 cm green · 80–150 cm yellow · < 80 cm red + beep.
 *    No echo -> all LEDs off.
 * Serial 115200 (TX only: RX is the red LED): the distance 4 times per second and a summary every 5 s.
 *
 *   arduino-cli compile --fqbn esp8266:esp8266:nodemcuv2 -u -p /dev/ttyUSB0 firmware/hw_test
 * Afterwards flash SolarSense again (firmware/esp_wifi.sh).
 */
const int PIN_TRIG = 16;   // D0
const int PIN_ECHO = 12;   // D6
const int PIN_GREEN = 5;   // D1
const int PIN_YELLOW = 4;  // D2
const int PIN_RED = 3;     // RX
const int PIN_BUZ_A = 15;  // D8
const int PIN_BUZ_B = 14;  // D5
const int PIN_FLASH = 0;   // FLASH key (LOW when pressed)
const float TRIP_CM = 80, CALM_CM = 150;

void leds(bool g, bool y, bool r) {
  digitalWrite(PIN_GREEN, g); digitalWrite(PIN_YELLOW, y); digitalWrite(PIN_RED, r);
}

// Push-pull square wave: D8 and D5 always opposite (blocking, fine for a test).
void beep(unsigned freq, unsigned ms) {
  unsigned long half = 500000UL / freq, end = millis() + ms;
  while ((long)(millis() - end) < 0) {
    digitalWrite(PIN_BUZ_A, HIGH); digitalWrite(PIN_BUZ_B, LOW);  delayMicroseconds(half);
    digitalWrite(PIN_BUZ_A, LOW);  digitalWrite(PIN_BUZ_B, HIGH); delayMicroseconds(half);
  }
  digitalWrite(PIN_BUZ_A, LOW); digitalWrite(PIN_BUZ_B, LOW);
  yield();
}

float readCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(3);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000UL);   // 25 ms ≈ 4 m
  return us == 0 ? -1 : us * 0.0343f / 2;
}

void selfTest() {
  Serial.println("\n[test] LEDs: green");  leds(1, 0, 0); delay(800);
  Serial.println("[test] LEDs: yellow");     leds(0, 1, 0); delay(800);
  Serial.println("[test] LEDs: red");        leds(0, 0, 1); delay(800);
  Serial.println("[test] LEDs: all three");  leds(1, 1, 1); delay(800);
  leds(0, 0, 0);
  Serial.println("[test] buzzer: 3 beeps (2, 3, 2 kHz)");
  beep(2000, 250); delay(150); beep(3000, 250); delay(150); beep(2000, 250);
  Serial.println("[test] done – now put your hand in front of the HC-SR04");
}

void setup() {
  Serial.begin(115200, SERIAL_8N1, SERIAL_TX_ONLY);   // frees RX for the red LED
  pinMode(PIN_TRIG, OUTPUT); pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_GREEN, OUTPUT); pinMode(PIN_YELLOW, OUTPUT); pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_BUZ_A, OUTPUT); pinMode(PIN_BUZ_B, OUTPUT);
  pinMode(PIN_FLASH, INPUT_PULLUP);
  digitalWrite(PIN_BUZ_A, LOW); digitalWrite(PIN_BUZ_B, LOW);
  delay(300);
  Serial.println("\n\nSolarSense hardware test");
  selfTest();
}

void loop() {
  static unsigned long lastPrint = 0, lastSum = 0, lastBeep = 0;
  static unsigned n = 0, echoes = 0;
  static float lo = 9999, hi = 0;
  if (digitalRead(PIN_FLASH) == LOW) { delay(40); if (digitalRead(PIN_FLASH) == LOW) selfTest(); }

  float cm = readCm();
  unsigned long now = millis();
  n++;
  if (cm < 0) leds(0, 0, 0);
  else {
    echoes++; lo = min(lo, cm); hi = max(hi, cm);
    leds(cm > CALM_CM, cm >= TRIP_CM && cm <= CALM_CM, cm < TRIP_CM);
    if (cm < TRIP_CM && now - lastBeep > 400) { lastBeep = now; beep(2500, 60); }
  }
  if (now - lastPrint >= 250) {
    lastPrint = now;
    if (cm < 0) Serial.println("[ultrasonic] no echo");
    else Serial.printf("[ultrasonic] %5.1f cm  %s\n", cm, cm < TRIP_CM ? "RED + beep" : cm <= CALM_CM ? "yellow" : "green");
  }
  if (now - lastSum >= 5000) {
    lastSum = now;
    if (echoes) Serial.printf("[summary] %u/%u readings echoed, %.0f–%.0f cm\n", echoes, n, lo, hi);
    else Serial.printf("[summary] 0/%u readings echoed: check VCC on VIN, GND, TRIG on D0, ECHO -> 1 kΩ -> D6\n", n);
    n = echoes = 0; lo = 9999; hi = 0;
  }
  delay(60);
}
