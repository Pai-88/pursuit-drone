/* The time-of-flight sensors' hardware half. Wiring, addresses and the strapping-pin rule are in tof_hw.h. ST's
 * VL53L5CX ultra lite driver comes through the SparkFun VL53L5CX Arduino library (it carries ST's ULD sources and an
 * Arduino Wire platform layer) and the VL53L1X through Pololu's library, both pinned in platformio.ini env:companion.
 */
#if defined(ARDUINO)
#include "tof_hw.h"

#include <Arduino.h>
#include <SparkFun_VL53L5CX_Library.h>
#include <VL53L1X.h>
#include <Wire.h>
#include <driver/gpio.h>
#include <stdio.h>
#include <string.h>

namespace {
constexpr uint32_t POLL_MS = 4;               /* between data-ready checks */
constexpr uint8_t FAILS_BEFORE_RECOVERY = 5;  /* consecutive bus failures */
constexpr uint32_t FRONT_SILENT_RECOVER_MS = 500;   /* 15 frames at 30 Hz; the front went blind at 80 ms (tof.h) */
constexpr uint8_t MAX_RECOVERIES = 20;        /* each restart allocates the driver's buffers again */

SparkFun_VL53L5CX front;
VL53L1X rear;
VL53L5CX_ResultsData res;
portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
TofRaw shared;                                /* touched only inside mux */
uint8_t cfg_hz = 30;                          /* 4x4 is fixed: TOF_FRONT_ZONES, the wire's grid (tof.h) */
bool rear_fitted = false;
uint8_t front_addr = 0;                       /* where the front was left by its start */
bool front_ok = false, rear_ok = false, front_found = false;
uint16_t errors = 0;
uint8_t recoveries = 0;
char report[192] = "tof: not started";
volatile bool report_ready = false;          /* report[] is written once by the task, then only read */

bool probe(uint8_t addr)
{
    Wire.beginTransmission(addr);
    return Wire.endTransmission() == 0;
}

void count_error()
{
    errors++;
    portENTER_CRITICAL(&mux);
    shared.i2c_errors = errors;
    portEXIT_CRITICAL(&mux);
}

void publish_flags()
{
    portENTER_CRITICAL(&mux);
    shared.front_found = front_found;
    shared.front_ok = front_ok;
    shared.rear_fitted = rear_fitted;
    shared.rear_ok = rear_ok;
    shared.i2c_errors = errors;
    portEXIT_CRITICAL(&mux);
}

/* One byte to a VL53L5CX register (16-bit index). */
bool front_write(uint8_t addr, uint16_t reg, uint8_t v)
{
    Wire.beginTransmission(addr);
    Wire.write((uint8_t)(reg >> 8));
    Wire.write((uint8_t)(reg & 0xFF));
    Wire.write(v);
    return Wire.endTransmission() == 0;
}

/* The bus and the XSHUT pin for tof_boot.h. */
class HwBootIo : public TofBootIo {
public:
    void rear_hold(bool off) override            /* only ever pulled low; released to the module's pull-up */
    {
        if (off) {
            digitalWrite(TOF_PIN_REAR_XSHUT, LOW);
            pinMode(TOF_PIN_REAR_XSHUT, OUTPUT_OPEN_DRAIN);
            digitalWrite(TOF_PIN_REAR_XSHUT, LOW);
        } else {
            pinMode(TOF_PIN_REAR_XSHUT, INPUT);
        }
    }
    void wait_ms(uint32_t ms) override { delay(ms); }
    bool probe(uint8_t addr) override { return ::probe(addr); }
    void front_move(uint8_t from, uint8_t to) override
    {
        /* page 0, the 7-bit address at 0x0004, page 2 at the new address: the ULD's vl53l5cx_set_i2c_address */
        if (front_write(from, 0x7fff, 0x00) && front_write(from, 0x0004, to)) front_write(to, 0x7fff, 0x02);
    }
    uint16_t rear_model_id(uint8_t addr) override
    {
        Wire.beginTransmission(addr);
        Wire.write((uint8_t)0x01);               /* IDENTIFICATION__MODEL_ID, 0x010F */
        Wire.write((uint8_t)0x0F);
        if (Wire.endTransmission() != 0) return 0;
        if (Wire.requestFrom(addr, (uint8_t)2) != 2) return 0;
        const uint16_t hi = (uint16_t)Wire.read();
        return (uint16_t)((hi << 8) | (uint16_t)Wire.read());
    }
};
HwBootIo boot_io;

/* The bus, then its pads at the drive strength of circuit 9 (tof_hw.h). */
void bus_begin()
{
    Wire.begin(TOF_PIN_SDA, TOF_PIN_SCL, TOF_I2C_HZ);
    tof_i2c_apply_drive([](int gpio, uint8_t level) {
        gpio_set_drive_capability((gpio_num_t)gpio, (gpio_drive_cap_t)level);
    });
}

void bus_clear()
{
    Wire.end();
    pinMode(TOF_PIN_SDA, INPUT_PULLUP);
    pinMode(TOF_PIN_SCL, OUTPUT_OPEN_DRAIN);
    for (int i = 0; i < 9; ++i) {             /* clock out a slave that holds SDA low mid-byte */
        digitalWrite(TOF_PIN_SCL, LOW);
        delayMicroseconds(5);
        digitalWrite(TOF_PIN_SCL, HIGH);
        delayMicroseconds(5);
    }
    pinMode(TOF_PIN_SCL, INPUT_PULLUP);
    bus_begin();
}

bool start_front()
{
    /* A rear module is held off here, so whatever answers at the default address is the front sensor. */
    uint8_t addr = 0;
    if (probe(TOF_ADDR_FRONT_MOVED)) addr = TOF_ADDR_FRONT_MOVED;      /* moved earlier this power-up */
    else if (probe(TOF_ADDR_DEFAULT)) addr = TOF_ADDR_DEFAULT;
    front_found = addr != 0;
    if (!front_found) return false;
    if (!front.begin(addr, Wire)) return false;                       /* uploads the sensor firmware */
    if (rear_fitted && addr == TOF_ADDR_DEFAULT) {
        if (!front.setAddress(TOF_ADDR_FRONT_MOVED)) return false;
        addr = TOF_ADDR_FRONT_MOVED;
    }
    front_addr = addr;
    /* 4x4 (16 zones, the ULD's VL53L5CX_RESOLUTION_4X4), before the frequency (UM2884 4.4); continuous mode. Sharpener,
     * target order and the rest stay at the driver's defaults: the conditions of the range table in tof.h. */
    if (!front.setResolution(TOF_FRONT_ZONES)) return false;
    if (!front.setRangingFrequency(cfg_hz)) return false;
    if (!front.setRangingMode(SF_VL53L5CX_RANGING_MODE::CONTINUOUS)) return false;
    return front.startRanging();
}

bool start_rear()
{
    rear = VL53L1X();                                                 /* just out of reset: back at 0x29 */
    rear.setBus(&Wire);
    rear.setTimeout(100);
    rear.setAddress(TOF_ADDR_REAR_MOVED);                             /* off 0x29 before anything else (tof_boot.h) */
    if (rear.last_status != 0 || !rear.init()) return false;
    if (!rear.setDistanceMode(VL53L1X::Short)) return false;          /* the ambient-immune mode (DS12385 Table 19) */
    if (!rear.setMeasurementTimingBudget(50000)) return false;
    rear.startContinuous(66);                                         /* about 15 Hz */
    return true;
}

void start_all()
{
    boot_io.rear_hold(true);
    delay(TOF_XSHUT_LOW_MS);
    front_ok = start_front();
    rear_ok = tof_rear_release(boot_io, rear_fitted) && start_rear();
    if (!rear_ok) boot_io.rear_hold(true);                            /* never left half started at 0x29 */
    publish_flags();
}

void task(void *)
{
    boot_io.rear_hold(true);
    bus_begin();
    rear_fitted = tof_rear_detect(boot_io);
    start_all();
    snprintf(report, sizeof(report), "tof: front %s (%s, %ux%u at %u Hz), rear %s",
             front_ok ? "ranging" : (front_found ? "FOUND BUT NOT STARTED" : "NOT FOUND"),
             front_ok ? (front_addr == TOF_ADDR_FRONT_MOVED ? "moved to 0x30" : "0x29") : "-", (unsigned)TOF_FRONT_W, (unsigned)TOF_FRONT_W,
             (unsigned)cfg_hz, rear_fitted ? (rear_ok ? "ranging at 0x31" : "FITTED BUT NOT STARTED") : "not fitted");
    report_ready = true;
    uint8_t fails = 0;
    uint32_t front_last = millis();
    for (;;) {
        bool bad = false;
        if (front_ok) {
            if (front.isDataReady()) {
                if (front.getRangingData(&res)) {
                    const uint32_t now = millis();
                    front_last = now;
                    portENTER_CRITICAL(&mux);
                    TofRawFront &f = shared.f;
                    f.frame++;
                    f.ms = now;
                    for (int i = 0; i < (int)TOF_FRONT_ZONES; ++i) {   /* 4x4: the ULD fills zones 0 to 15 */
                        f.mm[i] = res.distance_mm[i];
                        f.status[i] = res.target_status[i];
                        f.ntarget[i] = res.nb_target_detected[i];
                        f.ambient[i] = res.ambient_per_spad[i];
                    }
                    portEXIT_CRITICAL(&mux);
                } else {
                    bad = true;
                }
            }
            if ((uint32_t)(millis() - front_last) > FRONT_SILENT_RECOVER_MS) bad = true;
        }
        if (rear_ok && rear.dataReady()) {
            rear.read(false);
            if (rear.last_status != 0 || rear.timeoutOccurred()) {
                bad = true;
            } else {
                const uint32_t now = millis();
                portENTER_CRITICAL(&mux);
                shared.r.frame++;
                shared.r.ms = now;
                shared.r.mm = rear.ranging_data.range_mm;
                shared.r.status = (uint8_t)rear.ranging_data.range_status;
                portEXIT_CRITICAL(&mux);
            }
        }
        if (bad) {
            count_error();
            if (++fails >= FAILS_BEFORE_RECOVERY && recoveries < MAX_RECOVERIES) {
                /* the sectors are blind from here (no new frames) until both sensors run again */
                recoveries++;
                fails = 0;
                bus_clear();
                start_all();
                front_last = millis();
            }
        } else {
            fails = 0;
        }
        vTaskDelay(pdMS_TO_TICKS(POLL_MS));
    }
}
}

void tof_hw_begin(uint8_t front_hz)
{
    cfg_hz = front_hz < 1 ? 1 : (front_hz > 60 ? 60 : front_hz);      /* 4x4: 1 to 60 Hz (UM2884 Table 2) */
    xTaskCreatePinnedToCore(task, "tof", 8192, nullptr, 2, nullptr, 0);   /* core 0: the loop runs on core 1 */
}

void tof_hw_snapshot(TofRaw &out)
{
    portENTER_CRITICAL(&mux);
    out = shared;
    portEXIT_CRITICAL(&mux);
}

const char *tof_hw_boot_report() { return report_ready ? report : nullptr; }
#endif
