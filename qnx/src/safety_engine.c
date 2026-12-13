#include "vigilant_x/safety_engine.h"

#include <math.h>
#include <string.h>

#define VX_PI 3.14159265358979323846
#define VX_EARTH_RADIUS_M 6371000.0

typedef struct {
    double east_m;
    double north_m;
} VxVector2;

static bool finite_between(double value, double minimum, double maximum)
{
    return isfinite(value) && value >= minimum && value <= maximum;
}

static VxVector2 velocity_enu(double speed_mps, double course_deg)
{
    const double angle = course_deg * VX_PI / 180.0;
    const VxVector2 velocity = {
        speed_mps * sin(angle),
        speed_mps * cos(angle)
    };
    return velocity;
}

static VxVector2 relative_position_enu(
    const VxGpsSample *origin,
    const VxV2vPeer *peer
)
{
    const double latitude_mean_rad =
        ((origin->latitude_deg + peer->latitude_deg) / 2.0) * VX_PI / 180.0;
    const double delta_latitude_rad =
        (peer->latitude_deg - origin->latitude_deg) * VX_PI / 180.0;
    const double delta_longitude_rad =
        (peer->longitude_deg - origin->longitude_deg) * VX_PI / 180.0;
    const VxVector2 position = {
        delta_longitude_rad * VX_EARTH_RADIUS_M * cos(latitude_mean_rad),
        delta_latitude_rad * VX_EARTH_RADIUS_M
    };
    return position;
}

static bool valid_gps(const VxGpsSample *gps)
{
    return gps->valid &&
        finite_between(gps->latitude_deg, -90.0, 90.0) &&
        finite_between(gps->longitude_deg, -180.0, 180.0) &&
        finite_between(gps->speed_mps, 0.0, 150.0) &&
        finite_between(gps->course_deg, 0.0, 360.0);
}

static bool valid_peer(const VxV2vPeer *peer)
{
    return peer->authenticated &&
        peer->vehicle_id[0] != '\0' &&
        finite_between(peer->latitude_deg, -90.0, 90.0) &&
        finite_between(peer->longitude_deg, -180.0, 180.0) &&
        finite_between(peer->speed_mps, 0.0, 150.0) &&
        finite_between(peer->course_deg, 0.0, 360.0);
}

static uint16_t score_milli(double score)
{
    if (!isfinite(score) || score <= 0.0) {
        return 0U;
    }
    if (score >= 1.0) {
        return 1000U;
    }
    return (uint16_t)(score * 1000.0 + 0.5);
}

VxSafetyConfig vx_safety_default_config(void)
{
    const VxSafetyConfig config = {
        1000U, 250U, 1000U,
        8000U, 3000U, 8000U,
        4.0, 12.0
    };
    return config;
}

VxStatus vx_safety_evaluate(
    const VxSafetyConfig *config,
    const VxSensorFrame *frame,
    VxSafetyAssessment *assessment
)
{
    double maximum_score = 0.0;
    uint32_t closest_ttc_ms = VX_TTC_UNKNOWN_MS;
    double closest_distance_m = INFINITY;
    size_t peer_index;
    bool gps_is_usable;
    bool imu_is_usable;

    if (config == NULL || frame == NULL || assessment == NULL) {
        return VX_STATUS_INVALID_ARGUMENT;
    }
    if (frame->peer_count > VX_SAFETY_MAX_PEERS ||
        config->ttc_horizon_ms == 0U ||
        config->ttc_imminent_ms > config->ttc_warning_ms ||
        config->ttc_warning_ms > config->ttc_horizon_ms ||
        !finite_between(config->collision_radius_m, 0.1, 100.0) ||
        !finite_between(config->lateral_accel_limit_mps2, 0.1, 100.0)) {
        return VX_STATUS_INVALID_FRAME;
    }

    (void)memset(assessment, 0, sizeof(*assessment));
    assessment->sequence = frame->sequence;
    assessment->ttc_ms = VX_TTC_UNKNOWN_MS;
    assessment->closest_approach_m = INFINITY;
    assessment->risk_state = VX_RISK_CLEAR;

    gps_is_usable = valid_gps(&frame->gps) && frame->gps.age_ms <= config->max_gps_age_ms;
    imu_is_usable = frame->imu.valid &&
        finite_between(frame->imu.lateral_acceleration_mps2, -200.0, 200.0) &&
        frame->imu.age_ms <= config->max_imu_age_ms;
    assessment->input_health = gps_is_usable && imu_is_usable
        ? VX_INPUTS_VALID
        : VX_INPUTS_DEGRADED;

    if (!gps_is_usable || !imu_is_usable) {
        maximum_score = 0.5;
    }
    if (imu_is_usable) {
        const double lateral_score =
            fabs(frame->imu.lateral_acceleration_mps2) / config->lateral_accel_limit_mps2;
        if (lateral_score > maximum_score) {
            maximum_score = lateral_score;
        }
    }

    if (gps_is_usable) {
        const VxVector2 own_velocity = velocity_enu(frame->gps.speed_mps, frame->gps.course_deg);
        for (peer_index = 0U; peer_index < frame->peer_count; ++peer_index) {
            const VxV2vPeer *peer = &frame->peers[peer_index];
            VxVector2 relative_position;
            VxVector2 peer_velocity;
            VxVector2 relative_velocity;
            double distance_squared;
            double relative_speed_squared;
            double position_velocity_dot;
            double ttc_seconds;
            double time_to_closest_approach;
            double miss_east;
            double miss_north;
            double miss_distance;
            double discriminant;
            double closing_score;

            if (!valid_peer(peer) || peer->age_ms > config->max_v2v_age_ms) {
                continue;
            }
            ++assessment->authenticated_peers_considered;
            relative_position = relative_position_enu(&frame->gps, peer);
            peer_velocity = velocity_enu(peer->speed_mps, peer->course_deg);
            relative_velocity.east_m = peer_velocity.east_m - own_velocity.east_m;
            relative_velocity.north_m = peer_velocity.north_m - own_velocity.north_m;
            distance_squared = relative_position.east_m * relative_position.east_m +
                relative_position.north_m * relative_position.north_m;
            relative_speed_squared = relative_velocity.east_m * relative_velocity.east_m +
                relative_velocity.north_m * relative_velocity.north_m;
            if (distance_squared <= config->collision_radius_m * config->collision_radius_m) {
                closest_ttc_ms = 0U;
                closest_distance_m = sqrt(distance_squared);
                maximum_score = 1.0;
                continue;
            }
            if (relative_speed_squared < 1.0e-8) {
                continue;
            }

            position_velocity_dot =
                relative_position.east_m * relative_velocity.east_m +
                relative_position.north_m * relative_velocity.north_m;
            time_to_closest_approach = -position_velocity_dot / relative_speed_squared;
            if (time_to_closest_approach < 0.0) {
                continue;
            }

            miss_east = relative_position.east_m +
                relative_velocity.east_m * time_to_closest_approach;
            miss_north = relative_position.north_m +
                relative_velocity.north_m * time_to_closest_approach;
            miss_distance = sqrt(miss_east * miss_east + miss_north * miss_north);
            if (!isfinite(miss_distance) || miss_distance > config->collision_radius_m) {
                continue;
            }

            discriminant = position_velocity_dot * position_velocity_dot -
                relative_speed_squared * (
                    distance_squared - config->collision_radius_m * config->collision_radius_m
                );
            if (discriminant < 0.0) {
                continue;
            }
            ttc_seconds = (-position_velocity_dot - sqrt(discriminant)) /
                relative_speed_squared;
            if (ttc_seconds < 0.0 || ttc_seconds * 1000.0 > config->ttc_horizon_ms) {
                continue;
            }

            if (ttc_seconds * 1000.0 < (double)closest_ttc_ms) {
                closest_ttc_ms = (uint32_t)(ttc_seconds * 1000.0 + 0.5);
                closest_distance_m = miss_distance;
            }
            closing_score = 1.0 - ttc_seconds /
                ((double)config->ttc_horizon_ms / 1000.0);
            if (closing_score > maximum_score) {
                maximum_score = closing_score;
            }
        }
    }

    assessment->ttc_ms = closest_ttc_ms;
    assessment->closest_approach_m = closest_distance_m;
    assessment->risk_score_milli = score_milli(maximum_score);

    if (closest_ttc_ms <= config->ttc_imminent_ms) {
        assessment->risk_state = VX_RISK_IMMINENT;
    } else if (closest_ttc_ms <= config->ttc_warning_ms) {
        assessment->risk_state = VX_RISK_WARNING;
    } else if (maximum_score >= 0.5) {
        assessment->risk_state = VX_RISK_CAUTION;
    }
    return VX_STATUS_OK;
}
