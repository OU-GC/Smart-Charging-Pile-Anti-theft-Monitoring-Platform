#include "Arduino.h"
#include <humanstaticLite.h>
#include <SoftwareSerial.h>

// Pins and timing
#define RX_Pin A2               // SoftwareSerial RX, to radar TX
#define TX_Pin A3               // SoftwareSerial TX, to radar RX
#define INPUT_PIN 6             // Infrared sensor output
#define BUZZER_PIN 7            // Passive buzzer
#define BUZZER_FREQUENCY 1000   // Hz
#define MAX_COVER_COUNT 1000    // Event counter wraps after this value
#define INTERVAL 300            // Minimum time between Gun_Move events (ms)
#define LOOP_INTERVAL 200       // Radar polling interval (ms)

// Radar on SoftwareSerial
SoftwareSerial mySerial(RX_Pin, TX_Pin);
HumanStaticLite radar(&mySerial);

// Connector-unplug detection state
int coverCount = 1;
unsigned long previousMillis = 0;

// Time of the last radar poll
unsigned long loopPreviousMillis = 0;

// Unplug detection runs only while the radar reports a person nearby
bool gunDetectEnabled = false;

void setup() {
    // USB serial to the Raspberry Pi
    Serial.begin(115200);
    while (!Serial);
    Serial.println("Ready");

    // Radar
    mySerial.begin(115200);

    // Infrared sensor and buzzer
    pinMode(INPUT_PIN, INPUT);
    pinMode(BUZZER_PIN, OUTPUT);
    noTone(BUZZER_PIN);
}

// Send the latest radar reading to the Raspberry Pi as one JSON line
void handleRadarStatus() {
    if (radar.radarStatus != 0x00) {
        char jsonOutput[256];
        switch (radar.radarStatus) {
            case SOMEONE:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"SOMEONE\"}");
                Serial.println(jsonOutput);
                gunDetectEnabled = true;   // Person nearby: enable unplug detection
                break;
            case NOONE:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"NOONE\"}");
                Serial.println(jsonOutput);
                gunDetectEnabled = false;  // Nobody nearby: disable unplug detection
                noTone(BUZZER_PIN);
                break;
            case HUMANPARA:
                // Report body movement and enable unplug detection only when body_sign >= 7
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"HUMANPARA\",\"body_sign\":%d}", radar.bodysign_val);
                if (radar.bodysign_val >= 7) {
                    gunDetectEnabled = true;
                    Serial.println(jsonOutput);
                } else {
                    gunDetectEnabled = false;
                }
                break;
            case DETAILMESSAGE: {
                // Distances and speed are floats; AVR snprintf has no %f, so format them with dtostrf
                char disStatic[8], disMove[8], speed[8];
                dtostrf(radar.dis_static, 1, 1, disStatic);
                dtostrf(radar.dis_move, 1, 1, disMove);
                dtostrf(radar.speed, 1, 1, speed);
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"DETAILMESSAGE\",\"static_val\":%d,\"dis_static\":%s,\"dynamic_val\":%d,\"dis_move\":%s,\"speed\":%s}",
                         radar.static_val, disStatic, radar.dynamic_val, disMove, speed);
                Serial.println(jsonOutput);
                break;
            }
            default:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"UNKNOWN\"}");
                Serial.println(jsonOutput);
                break;
        }
    }
}

// Unplug detection: when the infrared sensor reads LOW (connector removed),
// sound the buzzer and send a Gun_Move event
void handleGunDetection() {
    int inputState = digitalRead(INPUT_PIN);
    unsigned long currentMillis = millis();
    char jsonOutput[256];

    if (inputState == LOW && (currentMillis - previousMillis >= INTERVAL)) {
        tone(BUZZER_PIN, BUZZER_FREQUENCY);
        snprintf(jsonOutput, sizeof(jsonOutput), "{\"Gun_Move\":\"Gun_Move\"}");
        Serial.println(jsonOutput);

        // Debug line (not JSON; the Raspberry Pi skips it)
        Serial.print("Time: ");
        Serial.print(currentMillis);
        Serial.print(" ms, Event: COVER ");
        Serial.println(coverCount);

        coverCount++;
        if (coverCount > MAX_COVER_COUNT) {
            coverCount = 1;
        }
        previousMillis = currentMillis;
    } else if (inputState != LOW) {
        // Connector in place: silence the buzzer
        noTone(BUZZER_PIN);
    }
}

void loop() {
    // Poll the radar every LOOP_INTERVAL ms without blocking
    unsigned long currentLoopMillis = millis();
    if (currentLoopMillis - loopPreviousMillis >= LOOP_INTERVAL) {
        loopPreviousMillis = currentLoopMillis;

        radar.HumanStatic_func(true);  // true: also read body movement parameters
        handleRadarStatus();
    }

    if (gunDetectEnabled) {
        handleGunDetection();
    } else {
        noTone(BUZZER_PIN);
    }
}
