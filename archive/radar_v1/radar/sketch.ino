#include <Servo.h>

// Defines Trig and Echo pins matching our wiring layout
const int trigPin = 7;
const int echoPin = 6;

// Defines LED and Buzzer pins
const int redLedPin = 4;
const int greenLedPin = 5;
const int buzzerPin = 3;

// Variables for the duration and the distance
long duration;
int distance;

Servo myServo; // Creates a servo object for controlling the servo motor

void setup() {
  pinMode(trigPin, OUTPUT);     // Sets the trigPin as an Output
  pinMode(echoPin, INPUT);      // Sets the echoPin as an Input
  pinMode(redLedPin, OUTPUT);   // Sets Red LED pin as an Output
  pinMode(greenLedPin, OUTPUT); // Sets Green LED pin as an Output
  pinMode(buzzerPin, OUTPUT);   // Sets Buzzer pin as an Output
  
  Serial.begin(9600);
  myServo.attach(9);            // Attaches servo motor to Digital Pin 9
}

void loop() {
  // Rotates the servo motor from 15 to 165 degrees
  for (int i = 15; i <= 165; i++) {
    myServo.write(i);
    delay(30);
    distance = calculateDistance(); // Calls function to calculate distance
    updateAlerts(distance);         // Updates LEDs and Buzzer based on distance
    
    Serial.print(i);        // Sends the current degree
    Serial.print(",");      // Sends a comma separator
    Serial.print(distance); // Sends the distance value
    Serial.print(".");      // Sends a period delimiter
  }

  // Repeats the rotation back from 165 to 15 degrees
  for (int i = 165; i > 15; i--) {
    myServo.write(i);
    delay(30);
    distance = calculateDistance();
    updateAlerts(distance);
    
    Serial.print(i);
    Serial.print(",");
    Serial.print(distance);
    Serial.print(".");
  }
}

// Function for calculating the distance measured by the Ultrasonic sensor
int calculateDistance() {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  
  // Sets the trigPin on HIGH state for 10 microseconds
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  
  duration = pulseIn(echoPin, HIGH); // Reads the echoPin
  distance = duration * 0.034 / 2;   // Calculates the distance in cm
  return distance;
}

// Function to control LEDs and Buzzer based on the measured distance
void updateAlerts(int dist) {
  if (dist < 15) {
    digitalWrite(redLedPin, HIGH);   // Turn on Red LED
    digitalWrite(greenLedPin, LOW);  // Turn off Green LED
    tone(buzzerPin, 1000);           // Play 1000Hz sound on Buzzer
  } else {
    digitalWrite(redLedPin, LOW);    // Turn off Red LED
    digitalWrite(greenLedPin, HIGH); // Turn on Green LED
    noTone(buzzerPin);               // Stop Buzzer sound
  }
}