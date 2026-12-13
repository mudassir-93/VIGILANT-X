#include "vigilant_x/safety_engine.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static VxSensorFrame base_frame(void)
{
    VxSensorFrame frame;
    (void)memset(&frame, 0, sizeof(frame));
    frame.sequence = 42U;
    frame.gps.latitude_deg = 33.7;
    frame.gps.longitude_deg = 73.0;
    frame.gps.speed_mps = 10.0;
    frame.gps.course_deg = 0.0;
    frame.gps.valid = true;
    frame.imu.valid = true;
    return frame;
}

static void test_clear_frame(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.sequence == 42U);
    assert(assessment.risk_state == VX_RISK_CLEAR);
    assert(assessment.ttc_ms == VX_TTC_UNKNOWN_MS);
    assert(assessment.input_health == VX_INPUTS_VALID);
    assert(assessment.risk_score_milli == 0U);
}

static void test_head_on_stationary_peer_is_imminent(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "peer-1", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg + 0.000220;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg;
    frame.peers[0].speed_mps = 0.0;
    frame.peers[0].course_deg = 0.0;
    frame.peers[0].authenticated = true;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.risk_state == VX_RISK_IMMINENT);
    assert(assessment.ttc_ms > 2000U && assessment.ttc_ms < 3000U);
    assert(assessment.authenticated_peers_considered == 1U);
}

static void test_receding_peer_is_not_collision_risk(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.gps.course_deg = 180.0;
    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "peer-away", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg + 0.000220;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg;
    frame.peers[0].speed_mps = 0.0;
    frame.peers[0].course_deg = 0.0;
    frame.peers[0].authenticated = true;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.risk_state == VX_RISK_CLEAR);
    assert(assessment.ttc_ms == VX_TTC_UNKNOWN_MS);
}

static void test_crossing_peer_uses_contact_time(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.gps.speed_mps = 0.0;
    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "crossing-peer", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg + 0.000100;
    frame.peers[0].speed_mps = 10.0;
    frame.peers[0].course_deg = 270.0;
    frame.peers[0].authenticated = true;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.risk_state == VX_RISK_IMMINENT);
    assert(assessment.ttc_ms > 500U && assessment.ttc_ms < 1000U);
    assert(assessment.closest_approach_m < config.collision_radius_m);
}

static void test_peer_inside_collision_radius_has_zero_ttc(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "near-peer", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg + 0.000010;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg;
    frame.peers[0].speed_mps = 10.0;
    frame.peers[0].course_deg = 0.0;
    frame.peers[0].authenticated = true;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.ttc_ms == 0U);
    assert(assessment.risk_score_milli == 1000U);
    assert(assessment.risk_state == VX_RISK_IMMINENT);
}

static void test_unauthenticated_peer_is_ignored(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "untrusted", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg + 0.000220;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg;
    frame.peers[0].speed_mps = 0.0;
    frame.peers[0].authenticated = false;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.authenticated_peers_considered == 0U);
    assert(assessment.risk_state == VX_RISK_CLEAR);
}

static void test_stale_v2v_peer_is_ignored(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "stale-peer", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = frame.gps.latitude_deg + 0.000220;
    frame.peers[0].longitude_deg = frame.gps.longitude_deg;
    frame.peers[0].speed_mps = 0.0;
    frame.peers[0].age_ms = config.max_v2v_age_ms + 1U;
    frame.peers[0].authenticated = true;

    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.authenticated_peers_considered == 0U);
    assert(assessment.risk_state == VX_RISK_CLEAR);
}

static void test_stale_primary_sensor_is_degraded(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.gps.age_ms = config.max_gps_age_ms + 1U;
    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.input_health == VX_INPUTS_DEGRADED);
    assert(assessment.risk_score_milli >= 500U);
    assert(assessment.risk_state == VX_RISK_CAUTION);
}

static void test_invalid_frame_and_pointers_fail_closed(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.gps.latitude_deg = NAN;
    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_OK);
    assert(assessment.input_health == VX_INPUTS_DEGRADED);
    assert(vx_safety_evaluate(NULL, &frame, &assessment) == VX_STATUS_INVALID_ARGUMENT);
    assert(vx_safety_evaluate(&config, NULL, &assessment) == VX_STATUS_INVALID_ARGUMENT);
    assert(vx_safety_evaluate(&config, &frame, NULL) == VX_STATUS_INVALID_ARGUMENT);
}

static void test_peer_count_is_bounded(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame = base_frame();
    VxSafetyAssessment assessment;

    frame.peer_count = VX_SAFETY_MAX_PEERS + 1U;
    assert(vx_safety_evaluate(&config, &frame, &assessment) == VX_STATUS_INVALID_FRAME);
}

int main(void)
{
    test_clear_frame();
    test_head_on_stationary_peer_is_imminent();
    test_receding_peer_is_not_collision_risk();
    test_crossing_peer_uses_contact_time();
    test_peer_inside_collision_radius_has_zero_ttc();
    test_unauthenticated_peer_is_ignored();
    test_stale_v2v_peer_is_ignored();
    test_stale_primary_sensor_is_degraded();
    test_invalid_frame_and_pointers_fail_closed();
    test_peer_count_is_bounded();
    (void)puts("qnx safety core host tests: 10 passed");
    return 0;
}
