/*
 * SolarSense – LOUDER buzzer test (ESP8266 NodeMCU), "push-pull".
 *   Buzzer leg 1 -> D8 · buzzer leg 2 -> D5   (NOT to G)
 * D8 and D5 switch in opposite directions: when one is 3.3 V the other is 0 V, so the buzzer
 * sees +3.3 V then -3.3 V – twice the swing of one pin against G, so it is louder.
 * It sweeps the pitch 1500 -> 5000 Hz (each note 0.3 s, printed in the Serial Monitor, 115200)
 * to find the note where YOUR buzzer is loudest. The blue LED on the board is lit during the sweep.
 */
const int PIN_A = 15;   // D8
const int PIN_B = 14;   // D5
const int PIN_LED = 2;  // on-board LED, lit when LOW

void pushPull(int freq, int ms) {
  unsigned long half = 500000UL / freq;
  unsigned long end = millis() + ms;
  while ((long)(millis() - end) < 0) {
    GPOS = (1 << PIN_A); GPOC = (1 << PIN_B);   // D8 high, D5 low – at the same instant
    delayMicroseconds(half);
    GPOS = (1 << PIN_B); GPOC = (1 << PIN_A);   // D5 high, D8 low
    delayMicroseconds(half);
  }
  GPOC = (1 << PIN_A) | (1 << PIN_B);           // both low = silent
  yield();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_A, OUTPUT); pinMode(PIN_B, OUTPUT); pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_A, LOW); digitalWrite(PIN_B, LOW);
  Serial.println("\nLouder buzzer test: buzzer between D8 and D5, pitch sweep");
}

void loop() {
  digitalWrite(PIN_LED, LOW);
  for (int f = 1500; f <= 5000; f += 250) {
    Serial.printf("%d Hz\n", f);
    pushPull(f, 300);
  }
  digitalWrite(PIN_LED, HIGH);
  Serial.println("-- pause --");
  delay(1500);
}
