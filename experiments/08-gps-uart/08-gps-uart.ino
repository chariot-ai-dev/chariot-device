// 08-gps-uart: u-blox GPS on a UART: NMEA sentence rate, fix quality, satellites, HDOP,
// position, and a UBX command to switch to 5 Hz (ArduPilot does the same at boot).
// Board: ESP32-C3 (Serial1 on GPIO20 RX / GPIO21 TX) or Uno / Nano (SoftwareSerial D8 RX /
// D9 TX, max 38400; Uno TX needs a 1 k / 2 k divider: the u-blox RX is 3.3 V).
#include <Arduino.h>

#if defined(ARDUINO_ARCH_ESP32)
HardwareSerial &gps = Serial1;
void gpsBegin(long b) { Serial1.begin(b, SERIAL_8N1, 20, 21); }
#else
#include <SoftwareSerial.h>
SoftwareSerial gps(8, 9);
void gpsBegin(long b) { gps.begin(b); }
#endif

long baud = 9600;
char line[100]; uint8_t n = 0;
uint16_t sentences = 0, bad = 0;
char fix = '0'; int sats = 0; float hdop = 0; char lat[16] = "", lon[16] = "", utc[12] = "";

bool checksumOk(const char *s) {     // "$...*hh"
  const char *star = strchr(s, '*');
  if (s[0] != '$' || !star) return false;
  uint8_t c = 0;
  for (const char *p = s + 1; p < star; p++) c ^= *p;
  return strtoul(star + 1, nullptr, 16) == c;
}

// copy field k (0 = sentence id) of a comma-separated sentence
void field(const char *s, int k, char *out, size_t sz) {
  while (k && *s) { if (*s++ == ',') k--; }
  size_t i = 0;
  while (*s && *s != ',' && *s != '*' && i < sz - 1) out[i++] = *s++;
  out[i] = 0;
}

void parse(const char *s) {
  if (!checksumOk(s)) { bad++; return; }
  sentences++;
  if (!strncmp(s + 3, "GGA", 3)) {
    char f[16];
    field(s, 1, utc, sizeof utc);
    field(s, 2, lat, sizeof lat); field(s, 4, lon, sizeof lon);
    field(s, 6, f, sizeof f); fix = f[0] ? f[0] : '0';
    field(s, 7, f, sizeof f); sats = atoi(f);
    field(s, 8, f, sizeof f); hdop = atof(f);
  }
}

void ubx(uint8_t cls, uint8_t id, const uint8_t *p, uint16_t len) {
  uint8_t a = 0, b = 0;
  uint8_t hdr[4] = {cls, id, (uint8_t)(len & 0xFF), (uint8_t)(len >> 8)};
  gps.write(0xB5); gps.write(0x62);
  for (uint8_t x : hdr) { gps.write(x); a += x; b += a; }
  for (uint16_t i = 0; i < len; i++) { gps.write(p[i]); a += p[i]; b += a; }
  gps.write(a); gps.write(b);
}

void setup() {
  Serial.begin(115200); delay(1500);
  gpsBegin(baud);
  Serial.println(F("08-gps-uart: status every 2 s. 'b <baud>' change local baud, '5' 5 Hz, '1' 1 Hz, 'v' raw on/off"));
}

void loop() {
  static bool raw = false;
  while (gps.available()) {
    char c = gps.read();
    if (raw) Serial.write(c);
    if (c == '$') n = 0;
    if (c == '\r' || c == '\n') { if (n) { line[n] = 0; parse(line); } n = 0; }
    else if (n < sizeof(line) - 1) line[n++] = c;
  }
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'b') { baud = Serial.parseInt(); gpsBegin(baud); Serial.print(F("local baud ")); Serial.println(baud); }
    else if (c == '5' || c == '1') {
      uint16_t ms = c == '5' ? 200 : 1000;
      uint8_t p[6] = {(uint8_t)(ms & 0xFF), (uint8_t)(ms >> 8), 1, 0, 1, 0};   // CFG-RATE, GPS time
      ubx(0x06, 0x08, p, 6);
      Serial.print(F("sent CFG-RATE ")); Serial.print(ms); Serial.println(F(" ms"));
    }
    else if (c == 'v') raw = !raw;
  }
  static uint32_t last = 0;
  if (millis() - last >= 2000) {
    last = millis();
    Serial.print(F("NMEA ")); Serial.print(sentences / 2.0, 1); Serial.print(F("/s bad=")); Serial.print(bad);
    Serial.print(F(" | utc ")); Serial.print(utc); Serial.print(F(" fix=")); Serial.print(fix);
    Serial.print(F(" sats=")); Serial.print(sats); Serial.print(F(" hdop=")); Serial.print(hdop, 1);
    Serial.print(F(" lat ")); Serial.print(lat); Serial.print(F(" lon ")); Serial.println(lon);
    sentences = 0;
  }
}
