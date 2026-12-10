/*
 * SolarSense – HC-SR04 + passive buzzer test (ESP8266 NodeMCU). Nothing else needed.
 *   HC-SR04 VCC -> VIN (5 V) · GND -> G · TRIG -> D0 · ECHO -> 1 kΩ -> D6
 *   Buzzer + -> 100 Ω -> D8 · other leg -> G
 * Start-up: two tones (low, high) = the buzzer works.
 * Then: hand closer than 40 cm -> beeps, faster as it gets closer (like a parking sensor),
 *       closer than 8 cm -> continuous tone. The on-board blue LED lights while something is near.
 * Serial Monitor 115200: the distance 5 times per second.
 */
const int PIN_TRIG = 16;   // D0
const int PIN_ECHO = 12;   // D6
const int PIN_BUZ  = 15;   // D8
const int PIN_LED  = 2;    // D4, on-board LED (lit when LOW)
const float NEAR_CM = 40, TOUCH_CM = 8;
#define BUZZER_CHECK 1   // 1 = also a short beep every second, to find a buzzer wiring problem (set 0 when it works)

float readCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(3);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 25000UL);   // 25 ms ≈ 4 m
  if (us == 0) return -1;                                 // no echo
  return us * 0.0343f / 2;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);
  tone(PIN_BUZ, 1000, 250); delay(300);
  tone(PIN_BUZ, 2000, 250); delay(300);
  Serial.println("\nHC-SR04 + buzzer test: put your hand in front of the sensor");
}

void loop() {
  static unsigned long lastBeep = 0, lastPrint = 0;
  float cm = readCm();
  unsigned long now = millis();
  bool near = cm > 0 && cm < NEAR_CM;

  if (cm > 0 && cm < TOUCH_CM) {
    tone(PIN_BUZ, 2500);                               // very close: continuous
  } else if (near) {
    unsigned long period = 80 + (unsigned long)((cm - TOUCH_CM) / (NEAR_CM - TOUCH_CM) * 520);
    if (now - lastBeep >= period) { lastBeep = now; tone(PIN_BUZ, 2500, 50); }
  } else {
    noTone(PIN_BUZ);
#if BUZZER_CHECK
    static unsigned long lastCheck = 0;
    if (now - lastCheck >= 1000) { lastCheck = now; tone(PIN_BUZ, 2000, 150); }
#endif
  }
  digitalWrite(PIN_LED, near ? LOW : HIGH);

  if (now - lastPrint >= 200) {
    lastPrint = now;
    if (cm < 0) Serial.println("no echo (nothing within 4 m, or check VCC on VIN / GND / TRIG / ECHO)");
    else Serial.printf("%5.1f cm%s\n", cm, near ? "  <- near: beep" : "");
  }
  delay(40);
}
