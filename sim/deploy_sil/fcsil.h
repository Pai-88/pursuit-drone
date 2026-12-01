/* fcsil.h: the C interface of the companion host library (libfcsil.dylib) for Simulink's C Caller blocks.
 *
 * Two functions, each called once per millisecond of simulated time by its own C Caller block in
 * sim/simulink/pursuit_sil.slx:
 *
 *   fcsil_companion   the XIAO ESP32-S3: firmware/src/companion compiled for the host, driven by the body of
 *                     main_companion.cpp loop() (fcsil_companion.cpp says which statement stands for which). Its 50 Hz
 *                     pass runs on every 20th call.
 *   fcsil_betaflight  the interface half of Betaflight 2026.6.2 on the Matrix 1S 4IN1: its MSP server (the replies
 *                     the companion's FcLink polls for), MSP_SET_RAW_RC with the 300 ms freshness rule and the MSP
 *                     OVERRIDE channel selection, the arming rules with MSP_SET_ARMING_DISABLED. The attitude loop,
 *                     the mixer and the motors are Simulink blocks, not here.
 *
 * Plain C types only, so Simulink's custom-code parser reads this header. All arrays are double and fixed size (the
 * sizes below are the C Caller port sizes). A byte stream is a double array: element 0 is the count, elements 1 to
 * count the bytes. Nothing here is a physical model: every number in comes from a Simulink block.
 */
#ifndef FCSIL_H
#define FCSIL_H

#ifdef __cplusplus
extern "C" {
#endif

/* ------------------------------------------------------------------ sizes -- */
#define FCSIL_CFG_N      24    /* run configuration (both functions take the same vector) */
#define FCSIL_SENS_N     82    /* companion inputs from the sensor blocks */
#define FCSIL_COMP_OUT_N 64    /* companion outputs */
#define FCSIL_BF_IN_N    26    /* Betaflight stand-in inputs */
#define FCSIL_BF_OUT_N   10    /* Betaflight stand-in outputs */
#define FCSIL_BYTES_N    260   /* a byte stream per call: count + up to 259 bytes */
#define FCSIL_RING_N     513   /* companion -> MaixCAM: total bytes sent so far + a 512-byte ring of them */
#define FCSIL_AICMD_N    68    /* MaixCAM -> companion: frame id, arrival ms, count, up to 65 bytes of one UART frame */

/* ------------------------------------------------------- configuration ---- */
#define FCSIL_CFG_HOVER_SEED      0   /* hover_seed stored in flash (FW-09); <= 0: none stored */
#define FCSIL_CFG_SEED_MEASURED   1   /* 1: the stored seed counts as measured (set_hover_seed(seed, true)) */
#define FCSIL_CFG_FLOW_SX         2   /* calibrated flow scale stored in flash, rad per count (0 = never calibrated) */
#define FCSIL_CFG_FLOW_SY         3
#define FCSIL_CFG_LAND_HEIGHT     4   /* land_height_m (> 0 overrides the compiled default) */
#define FCSIL_CFG_MAX_THROTTLE    5   /* > 0 overrides CompanionConfig::max_throttle (trial runs only) */
#define FCSIL_CFG_PASS_PHASE_MS   6   /* ms within the 20 ms period at which the companion's pass runs */
#define FCSIL_CFG_MSP_FIRST_MS    7   /* Betaflight: request written to first command handled, ms */
#define FCSIL_CFG_MSP_NEXT_MS     8   /* Betaflight: one more command per serial-task run, ms */
#define FCSIL_CFG_MSP_JITTER_MS   9   /* Betaflight: 0 to this many ms added to each reply */
#define FCSIL_CFG_SEED            10  /* jitter seed */
#define FCSIL_CFG_BOX_ERRORS      11  /* 1: Betaflight answers MSP_BOXIDS with an error (override never known) */
#define FCSIL_CFG_PID_PROFILE     12  /* Betaflight PID profile index reported (0 = the one with the limits) */
#define FCSIL_CFG_LAPTOP_BENCH    13  /* 1: the companion_laptop build (front sensor optional, Wi-Fi in flight) */
#define FCSIL_CFG_ACC_LSB         14  /* Betaflight accelerometer counts per g (0: 2048) */
#define FCSIL_CFG_LANDED_LENS_M   15  /* 3901-L0X lens above the floor when landed, m (main_companion.cpp LANDED_LENS_M) */
#define FCSIL_CFG_MASK_MM         16  /* bench mask applied to every front zone, mm (0: none) */

/* ------------------------------------------------------ companion inputs -- */
#define FCSIL_S_T_MS        0     /* simulation time, ms (integer valued) */
#define FCSIL_S_RANGE_FRAME 1     /* 3901-L0X range frame counter: a change means a frame arrived this ms */
#define FCSIL_S_RANGE_MM    2     /* its distance, mm (< 0: no reading) */
#define FCSIL_S_RANGE_Q     3     /* its quality, 0 to 255 */
#define FCSIL_S_FLOW_FRAME  4     /* flow frame counter */
#define FCSIL_S_FLOW_DX     5     /* counts in that frame */
#define FCSIL_S_FLOW_DY     6
#define FCSIL_S_FLOW_Q      7
#define FCSIL_S_FRONT_FOUND 8     /* a device answered at the front sensor's address at boot */
#define FCSIL_S_FRONT_OK    9     /* initialised and ranging */
#define FCSIL_S_FRONT_FRAME 10    /* front frame counter: a change means the hardware task read a frame this ms */
#define FCSIL_S_FRONT_MM    11    /* 16 zones, driver order (tof.h), mm */
#define FCSIL_S_FRONT_ST    27    /* 16 target status values */
#define FCSIL_S_FRONT_NT    43    /* 16 numbers of targets */
#define FCSIL_S_FRONT_AMB   59    /* 16 ambient rates, kcps/SPAD */
#define FCSIL_S_REAR_FITTED 75
#define FCSIL_S_REAR_OK     76
#define FCSIL_S_REAR_FRAME  77
#define FCSIL_S_REAR_MM     78
#define FCSIL_S_REAR_ST     79    /* VL53L1X range status (Pololu driver) */
#define FCSIL_S_I2C_ERRORS  80
#define FCSIL_S_AI_DEAD     81    /* 1: the MaixCAM's UART is silent (its power is off): nothing more arrives */

/* ----------------------------------------------------- companion outputs -- */
enum {
    FCSIL_O_PASS = 0, FCSIL_O_STREAM, FCSIL_O_MODE, FCSIL_O_THR, FCSIL_O_CH0, FCSIL_O_CH1, FCSIL_O_CH2, FCSIL_O_CH3,
    FCSIL_O_H, FCSIL_O_HVALID, FCSIL_O_VZ, FCSIL_O_VX, FCSIL_O_VY, FCSIL_O_FLOWV, FCSIL_O_HRAW, FCSIL_O_REASON,
    FCSIL_O_SHIELD, FCSIL_O_ARMHOLD, FCSIL_O_GDISARM, FCSIL_O_LANDIN, FCSIL_O_RCSENT, FCSIL_O_PARKED, FCSIL_O_REFUSED,
    FCSIL_O_REFUSAL, FCSIL_O_STALE, FCSIL_O_TOFBLIND, FCSIL_O_INTERLOCK, FCSIL_O_BCAP, FCSIL_O_BLAND, FCSIL_O_LATCHED,
    FCSIL_O_HAVECMD, FCSIL_O_CMDAGE, FCSIL_O_SRC, FCSIL_O_FSTATE, FCSIL_O_FD, FCSIL_O_FGUARD, FCSIL_O_RSTATE,
    FCSIL_O_RD, FCSIL_O_LIGHT, FCSIL_O_RANGEV, FCSIL_O_RANGE, FCSIL_O_ATTV, FCSIL_O_IMUV, FCSIL_O_ACCL,
    FCSIL_O_FCARMED, FCSIL_O_FCALIVE, FCSIL_O_ARMCMD, FCSIL_O_NEWCMD, FCSIL_O_CROLL, FCSIL_O_CPITCH, FCSIL_O_CYAW,
    FCSIL_O_CALT, FCSIL_O_CFLAGS, FCSIL_O_FAGE, FCSIL_O_HOLDSP, FCSIL_O_PROBE, FCSIL_O_FLOOROFF, FCSIL_O_RPS,
    FCSIL_O_DT, FCSIL_O_AIFRAMES, FCSIL_O_WIFI, FCSIL_O_FVALIDZ, FCSIL_O_AICRC, FCSIL_O_LOOPS
};

/* ---------------------------------------------- Betaflight stand-in I/O -- */
#define FCSIL_B_T_MS       0
#define FCSIL_B_ARM_SW     1   /* the pilot's ARM switch (AUX1) */
#define FCSIL_B_OVR_SW     2   /* the pilot's MSP OVERRIDE switch (AUX2) */
#define FCSIL_B_STICK      3   /* 4 pilot sticks, AETR microseconds */
#define FCSIL_B_ROLL       7   /* Betaflight's attitude estimate, deg (+ right wing down) */
#define FCSIL_B_PITCH      8   /* deg, + nose down */
#define FCSIL_B_YAW        9   /* deg, 0 to 360, + clockwise from above */
#define FCSIL_B_GYRO       10  /* 3 body rates, deg/s (roll, pitch, yaw) */
#define FCSIL_B_ACC        13  /* 3 body specific forces, m/s^2 (x forward, y right, z up through the top plate) */
#define FCSIL_B_VBAT       16  /* Betaflight's filtered cell voltage, V */
#define FCSIL_B_IBAT       17  /* A */
#define FCSIL_B_MAH        18  /* mAh drawn since power-up */
#define FCSIL_B_LQ         19  /* ELRS uplink link quality, % */
#define FCSIL_B_REPLY_DEAD 20  /* 1: replies stop reaching the companion (Betaflight still hears it) */
#define FCSIL_B_PORT_DEAD  21  /* 1: the MSP port is dead both ways */
#define FCSIL_B_ACC_UNCAL  22  /* 1: the accelerometer was never calibrated (raw reads 0) */
#define FCSIL_B_TILT_DEG   23  /* tilt of the estimate from level, deg (arming needs under small_angle 25) */
#define FCSIL_B_THR_MIN_US 24  /* min_check, us (arming needs the throttle channel below it) */
#define FCSIL_B_SPARE      25

enum {
    FCSIL_BO_CH0 = 0, FCSIL_BO_CH1, FCSIL_BO_CH2, FCSIL_BO_CH3, FCSIL_BO_ARMED, FCSIL_BO_MSPCTL, FCSIL_BO_ARMDIS,
    FCSIL_BO_RCAGE, FCSIL_BO_DISARMWHY, FCSIL_BO_REQS
};

/* The next call of either function starts a fresh power-up (Simulink's custom-code initializer calls this). */
void fcsil_new_run(void);
void fcsil_companion(const double *cfg, const double *sens, const double *fc_rx, const double *ai_cmd, double *out,
                     double *fc_tx, double *ai_ring);
void fcsil_betaflight(const double *cfg, const double *bf_in, const double *rx, double *bf_out, double *tx);
/* For checks outside Simulink: a compiled CompanionConfig default (0 hover_seed, 1 max_throttle, 2 land_height_m). */
double fcsil_default(int which);

#ifdef __cplusplus
}
#endif

#endif
