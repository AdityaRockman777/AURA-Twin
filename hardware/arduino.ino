
#include <Wire.h>
#include <hd44780.h>
#include <hd44780ioClass/hd44780_I2Cexp.h>

hd44780_I2Cexp lcd;

// ==========================================================
// SENSOR PINS
// ==========================================================

const int trigPin = 7;
const int echoPin = 8;
const int pirPin = 4;
const int ldrPin = A0;

// ==========================================================
// CONFIGURATION
// ==========================================================

const float MAX_DISTANCE_CM = 400.0;
const unsigned long ECHO_TIMEOUT_US = 30000;

unsigned long duration;
float distance;
int lightValue;
int motion;

unsigned long previousTime = 0;
int screen = 0;

// ==========================================================
// SETUP
// ==========================================================

void setup() {

  Serial.begin(9600);

  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
  pinMode(pirPin, INPUT);

  digitalWrite(trigPin, LOW);

  // Initialize LCD
  int status = lcd.begin(16, 2);

  if (status) {
    Serial.println("LCD initialization failed!");
    while (true);
  }

  lcd.backlight();
  lcd.clear();

  lcd.setCursor(0, 0);
  lcd.print("AURA-TWIN");

  lcd.setCursor(0, 1);
  lcd.print("System Starting");

  delay(2000);

  lcd.clear();
}

// ==========================================================
// MAIN LOOP
// ==========================================================

void loop() {

  // 1. ULTRASONIC SENSOR

  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);

  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);

  digitalWrite(trigPin, LOW);

  duration = pulseIn(
    echoPin,
    HIGH,
    ECHO_TIMEOUT_US
  );

  bool validDistance = false;

  if (duration > 0) {

    distance = duration * 0.0343 / 2.0;

    if (
      distance > 0 &&
      distance <= MAX_DISTANCE_CM
    ) {
      validDistance = true;
    }
  }

  // 2. LDR SENSOR

  lightValue = analogRead(ldrPin);

  // 3. PIR SENSOR

  motion = digitalRead(pirPin);

  // ========================================================
  // 4. SERIAL OUTPUT FOR PYTHON BRIDGE
  // FORMAT: SENSOR,DISTANCE,LDR,MOTION
  // ========================================================

  Serial.print("SENSOR,");

  if (validDistance) {
    Serial.print(distance, 2);
  }
  else {
    Serial.print("INVALID");
  }

  Serial.print(",");
  Serial.print(lightValue);

  Serial.print(",");
  Serial.println(motion);

  // ========================================================
  // 5. LCD DISPLAY
  // ========================================================

  if (millis() - previousTime >= 2000) {

    previousTime = millis();

    screen = !screen;

    lcd.clear();

    if (screen == 0) {

      lcd.setCursor(0, 0);
      lcd.print("WATER DISTANCE");

      lcd.setCursor(0, 1);

      if (validDistance) {

        lcd.print(distance, 1);
        lcd.print(" cm");

      }
      else {

        lcd.print("Invalid Reading");

      }
    }

    else {

      lcd.setCursor(0, 0);
      lcd.print("Light:");
      lcd.print(lightValue);

      lcd.setCursor(0, 1);
      lcd.print("Motion:");

      if (motion == HIGH) {
        lcd.print("DETECTED");
      }
      else {
        lcd.print("NO MOTION");
      }
    }
  }

  delay(200);
}

