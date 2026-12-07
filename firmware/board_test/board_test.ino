/*
 * Board test – SolarSense
 * Blinks the on-board LED and prints a message every second.
 * Open the Serial Monitor at 115200 baud to see it.
 * Works on ESP32 and ESP8266.
 */
#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif

int n = 0;

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
  delay(500);
  Serial.println();
  Serial.println("=== Board test: the board is alive! ===");
#ifdef ESP8266
  Serial.printf("Chip: ESP8266, ID %08X\n", ESP.getChipId());
#else
  Serial.printf("Chip: %s rev %d, %d cores\n", ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores());
#endif
}

void loop() {
  digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
  Serial.printf("tick %d\n", n++);
  delay(1000);
}
