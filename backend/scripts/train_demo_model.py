#!/usr/bin/env python3
"""Train and report the synthetic-only advisory model artifact."""

from __future__ import annotations

import json

from vigilant_x.ml import MODEL_PATH, train_synthetic_model


def main() -> int:
    artifact = train_synthetic_model()
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote synthetic advisory model: {MODEL_PATH}")
    print(f"model_id={artifact['model_id']}")
    print(f"training_samples={artifact['training_samples']}")
    print(f"validation_samples={artifact['validation_samples']}")
    print(f"validation_accuracy={artifact['validation_accuracy']:.3f}")
    print(f"validation_brier_score={artifact['validation_brier_score']:.3f}")
    print("dataset=synthetic only; no real crash data; advisory_only=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
