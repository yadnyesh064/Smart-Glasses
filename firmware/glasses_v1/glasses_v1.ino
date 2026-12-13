// Smart glasses v1 - XIAO ESP32S3 Sense. Stage 1 firmware (not yet compiled or tested on hardware).
// Does: BLE text -> OLED, button -> record JPEG frames to SD with LED on, BLE "PHOTO" -> send JPEG.
// Arduino IDE: board XIAO_ESP32S3, PSRAM "OPI PSRAM". Library: U8g2.
#include <Wire.h>
#include <U8g2lib.h>
#include <SPI.h>
#include <SD.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include "esp_camera.h"

#define PIN_REC_LED 43   // D6
#define PIN_BUTTON  44   // D7, other side to GND
#define PIN_SD_CS   21

#define SVC_UUID "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define RX_UUID  "6e400002-b5a3-f393-e0a9-e50e24dcca9e"  // phone -> glasses
#define TX_UUID  "6e400003-b5a3-f393-e0a9-e50e24dcca9e"  // glasses -> phone

U8G2_SSD1306_64X32_1F_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);
BLECharacteristic *tx;
File video;
bool recording = false, sdOk = false, camOk = false;
volatile bool photoWanted = false, textDirty = true;
char message[64] = "Ready";
portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

class RxCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = c->getValue().c_str();
    if (v == "PHOTO") { photoWanted = true; return; }
    portENTER_CRITICAL(&lock);
    strncpy(message, v.c_str(), sizeof(message) - 1);
    textDirty = true;
    portEXIT_CRITICAL(&lock);
  }
};

class SrvCb : public BLEServerCallbacks {
  void onDisconnect(BLEServer *s) override { s->getAdvertising()->start(); }
};

// '|' splits lines, e.g. "<- LEFT|200 m"
void showMessage() {
  char copy[64];
  portENTER_CRITICAL(&lock);
  memcpy(copy, message, sizeof(copy));
  textDirty = false;
  portEXIT_CRITICAL(&lock);
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  int y = 10;
  for (char *line = strtok(copy, "|"); line && y <= 32; line = strtok(NULL, "|"), y += 11)
    oled.drawStr(0, y, line);
  oled.sendBuffer();
}

bool startCamera() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0; c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = 15; c.pin_d1 = 17; c.pin_d2 = 18; c.pin_d3 = 16;
  c.pin_d4 = 14; c.pin_d5 = 12; c.pin_d6 = 11; c.pin_d7 = 48;
  c.pin_xclk = 10; c.pin_pclk = 13; c.pin_vsync = 38; c.pin_href = 47;
  c.pin_sccb_sda = 40; c.pin_sccb_scl = 39;
  c.pin_pwdn = -1; c.pin_reset = -1;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_VGA;
  c.jpeg_quality = 12;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  return esp_camera_init(&c) == ESP_OK;
}

void toggleRecording() {
  if (recording) {
    video.close();
    recording = false;
  } else if (sdOk && camOk) {
    char name[24];
    int n = 0;
    do { snprintf(name, sizeof(name), "/vid%03d.mjpeg", n++); } while (SD.exists(name));
    video = SD.open(name, FILE_WRITE);
    recording = (bool)video;
  }
  digitalWrite(PIN_REC_LED, recording);
}

// Packet protocol: "IMG:<bytes>", raw chunks, "END"
void sendPhoto() {
  if (!camOk) return;
  digitalWrite(PIN_REC_LED, HIGH);
  camera_fb_t *fb = esp_camera_fb_get();
  if (fb) {
    String head = "IMG:" + String(fb->len);
    tx->setValue(head.c_str()); tx->notify(); delay(20);
    for (size_t i = 0; i < fb->len; i += 180) {  // phone must request MTU >= 185
      tx->setValue(fb->buf + i, min((size_t)180, fb->len - i));
      tx->notify();
      delay(15);
    }
    tx->setValue("END"); tx->notify();
    esp_camera_fb_return(fb);
  }
  digitalWrite(PIN_REC_LED, recording);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_REC_LED, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  oled.begin();
  camOk = startCamera();
  SPI.begin(7, 8, 9, PIN_SD_CS);
  sdOk = SD.begin(PIN_SD_CS);

  BLEDevice::init("MyGlasses");
  BLEDevice::setMTU(247);
  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(new SrvCb());
  BLEService *svc = server->createService(SVC_UUID);
  tx = svc->createCharacteristic(TX_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  tx->addDescriptor(new BLE2902());
  BLECharacteristic *rx = svc->createCharacteristic(RX_UUID, BLECharacteristic::PROPERTY_WRITE);
  rx->setCallbacks(new RxCb());
  svc->start();
  server->getAdvertising()->addServiceUUID(SVC_UUID);
  server->getAdvertising()->start();

  if (!camOk) strcpy(message, "CAM ERROR");
  else if (!sdOk) strcpy(message, "NO SD CARD");
}

void loop() {
  static bool last = HIGH;
  bool now = digitalRead(PIN_BUTTON);
  if (last == HIGH && now == LOW) { toggleRecording(); delay(50); }
  last = now;

  if (textDirty) showMessage();
  if (photoWanted) { photoWanted = false; sendPhoto(); }

  if (recording) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (fb) {
      if (video.write(fb->buf, fb->len) != fb->len) toggleRecording();  // card full or failed
      esp_camera_fb_return(fb);
    }
  }
  delay(5);
}
