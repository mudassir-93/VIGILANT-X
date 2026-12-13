from datetime import UTC, datetime

import pytest

from vigilant_x.demo import SCENARIO_STEPS, generate_crossing_frames
from vigilant_x.qnx_adapter import MockSafetyEngineAdapter


def test_crossing_demo_emits_two_trusted_vehicles_and_ttc_changes() -> None:
    adapter = MockSafetyEngineAdapter()
    start = datetime(2026, 12, 13, tzinfo=UTC)

    first = generate_crossing_frames(0, start)
    first_risks = [adapter.assess(frame) for frame in first]
    first_ttc = [
        next(item for item in risk.evidence if item.source == "v2v_proximity").time_to_collision_s
        for risk in first_risks
    ]
    assert all(value is not None and value > 0 for value in first_ttc)
    assert {frame.vehicle_id for frame in first} == {"VX-NORTH", "VX-EAST"}

    final = generate_crossing_frames(SCENARIO_STEPS - 1, start)
    final_risks = [adapter.assess(frame) for frame in final]
    final_ttc = [
        next(item for item in risk.evidence if item.source == "v2v_proximity").time_to_collision_s
        for risk in final_risks
    ]
    assert final_ttc == [0.0, 0.0]
    assert all(risk.advisory_only and not risk.direct_vehicle_control for risk in final_risks)


def test_crossing_demo_rejects_out_of_range_tick_and_naive_timestamp() -> None:
    with pytest.raises(ValueError):
        generate_crossing_frames(SCENARIO_STEPS)
    with pytest.raises(ValueError):
        generate_crossing_frames(0, datetime(2026, 12, 13))
