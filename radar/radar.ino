#include "Arduino.h"
#include <humanstaticLite.h>
#include <SoftwareSerial.h>

// 常數定義
#define RX_Pin A2
#define TX_Pin A3
#define INPUT_PIN 6         // 紅外線感測器輸入腳位
#define BUZZER_PIN 7        // 蜂鳴器輸出腳位
#define BUZZER_FREQUENCY 1000
#define MAX_COVER_COUNT 1000
#define INTERVAL 300        // 間隔時間 (毫秒)
#define LOOP_INTERVAL 200   // loop() 中的非阻塞延遲時間

// 初始化物件
SoftwareSerial mySerial(RX_Pin, TX_Pin);
HumanStaticLite radar(&mySerial);

// 拔槍偵測（紅外線 + 蜂鳴器）相關變數
int coverCount = 1;
unsigned long previousMillis = 0;

// 非阻塞 delay
unsigned long loopPreviousMillis = 0;

// 控制拔槍偵測功能是否啟動的旗標（雷達偵測到有人時才啟用）
bool gunDetectEnabled = false;

void setup() {
    // 初始化 Serial
    Serial.begin(115200);
    while (!Serial);
    Serial.println("Ready");

    // 初始化 SoftwareSerial
    mySerial.begin(115200);

    // 初始化紅外線與蜂鳴器腳位（拔槍偵測）
    pinMode(INPUT_PIN, INPUT);
    pinMode(BUZZER_PIN, OUTPUT);
    noTone(BUZZER_PIN); // 確保蜂鳴器初始狀態為關閉
}

void handleRadarStatus() {
    if (radar.radarStatus != 0x00) {
        char jsonOutput[256];
        switch (radar.radarStatus) {
            case SOMEONE:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"SOMEONE\"}");
                Serial.println(jsonOutput); // 發送 JSON 資料
                gunDetectEnabled = true; // 啟動拔槍偵測
                break;
            case NOONE:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"NOONE\"}");
                Serial.println(jsonOutput); // 發送 JSON 資料
                gunDetectEnabled = false; // 關閉拔槍偵測
                noTone(BUZZER_PIN);       // 確保蜂鳴器關閉
                break;
            case HUMANPARA:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"HUMANPARA\",\"body_sign\":%d}", radar.bodysign_val);
                if (radar.bodysign_val >= 7) {
                    gunDetectEnabled = true; // 當 body_sign 大於或等於 7 時，啟用拔槍偵測
                    Serial.println(jsonOutput); // 發送 JSON 資料
                } else {
                    gunDetectEnabled = false; // 當 body_sign 小於 7 時，關閉拔槍偵測
                }
                break;
            case DETAILMESSAGE:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"DETAILMESSAGE\",\"static_val\":%d,\"dis_static\":%d,\"dynamic_val\":%d,\"dis_move\":%d,\"speed\":%d}", 
                         radar.static_val, radar.dis_static, radar.dynamic_val, radar.dis_move, radar.speed);
                Serial.println(jsonOutput); // 發送 JSON 資料
                break;
            default:
                snprintf(jsonOutput, sizeof(jsonOutput), "{\"status\":\"UNKNOWN\"}");
                Serial.println(jsonOutput); // 發送 JSON 資料
                break;
        }
    }
}

// 拔槍偵測：紅外線被遮蔽（充電槍被拔）時鳴響蜂鳴器並送出 Gun_Move 訊號
void handleGunDetection() {
    int inputState = digitalRead(INPUT_PIN);
    unsigned long currentMillis = millis();
    char jsonOutput[256];

    if (inputState == LOW && (currentMillis - previousMillis >= INTERVAL)) {
        // 偵測到物體且間隔時間已到
        tone(BUZZER_PIN, BUZZER_FREQUENCY); // 蜂鳴器發聲
        snprintf(jsonOutput, sizeof(jsonOutput), "{\"Gun_Move\":\"Gun_Move\"}");
        Serial.println(jsonOutput); // 發送 JSON 資料
        Serial.print("Time: ");
        Serial.print(currentMillis);
        Serial.print(" ms, Event: COVER ");
        Serial.println(coverCount);

        coverCount++; // 計數器加 1
        if (coverCount > MAX_COVER_COUNT) {
            coverCount = 1; // 超過上限時重置計數器
        }
        previousMillis = currentMillis; // 更新觸發時間
    } else if (inputState != LOW) {
        // 未偵測到物體
        noTone(BUZZER_PIN); // 停止蜂鳴器發聲
    }
}

void loop() {
    // 非阻塞延遲管理
    unsigned long currentLoopMillis = millis();
    if (currentLoopMillis - loopPreviousMillis >= LOOP_INTERVAL) {
        loopPreviousMillis = currentLoopMillis;

        // 啟用人體活動參數打印
        radar.HumanStatic_func(true);

        // 處理 radarStatus
        handleRadarStatus();
    }

    // 拔槍偵測控制
    if (gunDetectEnabled) {
        handleGunDetection();
    } else {
        noTone(BUZZER_PIN); // 確保蜂鳴器關閉
    }
}


