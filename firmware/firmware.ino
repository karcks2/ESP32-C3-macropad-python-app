#include <Arduino.h>
const int pins[] = {2, 4, 10, 8};
const char keys[] = {'a', 'b', 'c', 'd'};
bool lastReading[4], buttonState[4];
unsigned long lastDebounce[4] = {0};
void setup() {
    Serial.begin(115200);
    for (int i = 0; i < 4; i++) {
        pinMode(pins[i], INPUT_PULLUP);
        lastReading[i] = buttonState[i] = digitalRead(pins[i]);
    }
}
void loop() {
    for (int i = 0; i < 4; i++) {
        bool reading = digitalRead(pins[i]);
        if (reading != lastReading[i]) lastDebounce[i] = millis();
        if (millis() - lastDebounce[i] >= 30 && reading != buttonState[i]) {
            buttonState[i] = reading;
            if (reading == LOW) Serial.println(keys[i]);
        }
        lastReading[i] = reading;
    }
    delay(1);
}
