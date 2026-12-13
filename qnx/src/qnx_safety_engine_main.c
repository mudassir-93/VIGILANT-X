#include "vigilant_x/safety_engine.h"

#include <stdio.h>
#include <string.h>

static const char *risk_name(VxRiskState state)
{
    switch (state) {
    case VX_RISK_CAUTION:
        return "caution";
    case VX_RISK_WARNING:
        return "warning";
    case VX_RISK_IMMINENT:
        return "imminent";
    case VX_RISK_CLEAR:
    default:
        return "clear";
    }
}

static int run_self_test(void)
{
    VxSafetyConfig config = vx_safety_default_config();
    VxSensorFrame frame;
    VxSafetyAssessment assessment;
    VxStatus status;

    (void)memset(&frame, 0, sizeof(frame));
    frame.sequence = 1U;
    frame.gps.latitude_deg = 33.700000;
    frame.gps.longitude_deg = 73.000000;
    frame.gps.speed_mps = 10.0;
    frame.gps.course_deg = 0.0;
    frame.gps.valid = true;
    frame.imu.lateral_acceleration_mps2 = 0.0;
    frame.imu.valid = true;
    frame.peer_count = 1U;
    (void)strncpy(frame.peers[0].vehicle_id, "stationary-peer", sizeof(frame.peers[0].vehicle_id) - 1U);
    frame.peers[0].latitude_deg = 33.700220;
    frame.peers[0].longitude_deg = 73.000000;
    frame.peers[0].speed_mps = 0.0;
    frame.peers[0].course_deg = 0.0;
    frame.peers[0].authenticated = true;

    status = vx_safety_evaluate(&config, &frame, &assessment);
    if (status != VX_STATUS_OK) {
        (void)fprintf(stderr, "self-test failed: safety engine status %d\n", (int)status);
        return 1;
    }
#ifdef __QNXNTO__
    (void)printf("runtime=qnx-neutrino ");
#else
    (void)printf("runtime=host-simulation ");
#endif
    (void)printf(
        "qnx_execution=%s sequence=%llu risk=%s score_milli=%u ttc_ms=%u peers=%u direct_actuation=false\n",
#ifdef __QNXNTO__
        "true",
#else
        "false",
#endif
        (unsigned long long)assessment.sequence,
        risk_name(assessment.risk_state),
        (unsigned int)assessment.risk_score_milli,
        (unsigned int)assessment.ttc_ms,
        (unsigned int)assessment.authenticated_peers_considered
    );
    return assessment.risk_state == VX_RISK_IMMINENT ? 0 : 1;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--self-test") == 0) {
        return run_self_test();
    }
    (void)fprintf(stderr, "usage: %s --self-test\n", argv[0]);
    return 2;
}
