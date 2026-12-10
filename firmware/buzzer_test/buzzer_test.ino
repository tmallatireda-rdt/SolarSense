/*
 * SolarSense – buzzer-only test (ESP8266 NodeMCU).
 *   Buzzer leg 1 -> D8 (or D5) · buzzer leg 2 -> G
 * Every cycle, for D8 then D5:
 *   1. a tone (melody 1 kHz -> 2 kHz -> 3 kHz)   = what a PASSIVE buzzer needs
 *   2. the pin simply ON for 0.6 s               = what an ACTIVE buzzer needs
 * The blue LED on the board is lit during each test. Serial Monitor 115200 says what is playing.
 */
const int PIN_LED = 2;                       // on-board LED, lit when LOW
const int PINS[] = {15, 14};                 // D8, D5
const char *NAMES[] = {"D8", "D5"};

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  for (int p : PINS) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.println("\nBuzzer test: D8 then D5, tone then steady ON");
}

void loop() {
  for (int i = 0; i < 2; i++) {
    int p = PINS[i];
    digitalWrite(PIN_LED, LOW);
    Serial.printf("%s: tone (passive buzzer)\n", NAMES[i]);
    for (int f : {1000, 2000, 3000}) { tone(p, f); delay(250); }
    noTone(p);
    delay(150);
    Serial.printf("%s: steady ON (active buzzer)\n", NAMES[i]);
    digitalWrite(p, HIGH); delay(600); digitalWrite(p, LOW);
    digitalWrite(PIN_LED, HIGH);
    delay(700);
  }
}
