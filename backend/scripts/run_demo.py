#!/usr/bin/env python3
"""Stream the deterministic two-vehicle V2V scenario into a local API."""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime

from websockets.sync.client import connect

from vigilant_x.demo import SCENARIO_INTERVAL_SECONDS, SCENARIO_STEPS, generate_crossing_frames


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="ws://127.0.0.1:8000/ws/telemetry")
    parser.add_argument("--interval", type=float, default=SCENARIO_INTERVAL_SECONDS)
    parser.add_argument("--ticks", type=int, default=SCENARIO_STEPS)
    args = parser.parse_args()
    if not 0 <= args.interval <= 10:
        parser.error("--interval must be between 0 and 10 seconds")
    if not 1 <= args.ticks <= SCENARIO_STEPS:
        parser.error(f"--ticks must be between 1 and {SCENARIO_STEPS}")

    try:
        with connect(args.url, open_timeout=5, close_timeout=2, max_size=65_536) as socket:
            initial = json.loads(socket.recv())
            previous_sequences = {
                item["frame"]["vehicle_id"]: item["frame"]["sequence"]
                for item in initial.get("vehicles", [])
            }
            print("VIGILANT-X synthetic demo · WebSocket connected · no vehicle actuation")
            for tick in range(args.ticks):
                frames = generate_crossing_frames(tick, datetime.now(UTC))
                for frame in frames:
                    sequence = previous_sequences.get(frame.vehicle_id, 0) + 1
                    frame = frame.model_copy(update={"sequence": sequence})
                    socket.send(frame.model_dump_json())
                    snapshot = json.loads(socket.recv())
                    accepted = next(
                        item for item in snapshot["vehicles"]
                        if item["frame"]["vehicle_id"] == frame.vehicle_id
                    )
                    previous_sequences[frame.vehicle_id] = sequence
                    v2v = next(
                        (item for item in accepted["risk"]["evidence"] if item["source"] == "v2v_proximity"),
                        None,
                    )
                    if v2v and v2v.get("time_to_collision_s") is not None:
                        ttc = f"{v2v['time_to_collision_s']:.2f}s"
                        distance = f"{v2v['distance_m']:.1f}m"
                    else:
                        ttc, distance = "—", "—"
                    print(
                        f"tick={tick:02d} vehicle={frame.vehicle_id:<9} "
                        f"risk={accepted['risk']['level']:<8} score={accepted['risk']['score']:.2f} "
                        f"distance={distance:<7} ttc={ttc} qnx_execution=false"
                    )
                if args.interval and tick + 1 < args.ticks:
                    time.sleep(args.interval)
    except OSError as error:
        parser.exit(2, f"Cannot connect to {args.url}: {error}\nStart the local API first.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
