#ifndef VIGILANT_X_SAFETY_ENGINE_H
#define VIGILANT_X_SAFETY_ENGINE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define VX_SAFETY_MAX_PEERS 16U
#define VX_TTC_UNKNOWN_MS UINT32_MAX

typedef struct {
    double latitude_deg;
    double longitude_deg;
    double speed_mps;
    double course_deg;
    uint64_t age_ms;
    bool valid;
} VxGpsSample;

typedef struct {
    double lateral_acceleration_mps2;
    uint64_t age_ms;
    bool valid;
} VxImuSample;

typedef struct {
    char vehicle_id[32];
    double latitude_deg;
    double longitude_deg;
    double speed_mps;
    double course_deg;
    uint64_t age_ms;
    bool authenticated;
} VxV2vPeer;

typedef struct {
    uint64_t sequence;
    uint64_t received_monotonic_ms;
    VxGpsSample gps;
    VxImuSample imu;
    size_t peer_count;
    VxV2vPeer peers[VX_SAFETY_MAX_PEERS];
} VxSensorFrame;

typedef struct {
    uint64_t max_gps_age_ms;
    uint64_t max_imu_age_ms;
    uint64_t max_v2v_age_ms;
    uint32_t ttc_warning_ms;
    uint32_t ttc_imminent_ms;
    uint32_t ttc_horizon_ms;
    double collision_radius_m;
    double lateral_accel_limit_mps2;
} VxSafetyConfig;

typedef enum {
    VX_RISK_CLEAR = 0,
    VX_RISK_CAUTION = 1,
    VX_RISK_WARNING = 2,
    VX_RISK_IMMINENT = 3
} VxRiskState;

typedef enum {
    VX_INPUTS_VALID = 0,
    VX_INPUTS_DEGRADED = 1
} VxInputHealth;

typedef enum {
    VX_STATUS_OK = 0,
    VX_STATUS_INVALID_ARGUMENT = 1,
    VX_STATUS_INVALID_FRAME = 2
} VxStatus;

typedef struct {
    uint64_t sequence;
    VxRiskState risk_state;
    VxInputHealth input_health;
    uint16_t risk_score_milli;
    uint32_t ttc_ms;
    double closest_approach_m;
    uint16_t authenticated_peers_considered;
} VxSafetyAssessment;

/* Prototype defaults; review against hazard analysis before safety use. */
VxSafetyConfig vx_safety_default_config(void);

/* Bounded, allocation-free advisory computation. No actuator outputs exist. */
VxStatus vx_safety_evaluate(
    const VxSafetyConfig *config,
    const VxSensorFrame *frame,
    VxSafetyAssessment *assessment
);

#ifdef __cplusplus
}
#endif

#endif
