"""Small, explicitly synthetic logistic model used for advisory demonstrations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from itertools import product
from math import exp, isfinite
from pathlib import Path
from typing import Protocol

from vigilant_x.schemas import RiskEvidence, SensorFrame

FEATURE_ORDER = ("gps_uncertainty", "lateral_dynamics", "yaw_dynamics", "vision_supplement")
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "synthetic-risk-v1.json"


@dataclass(frozen=True)
class ModelPrediction:
    score: float
    confidence: float
    model_id: str

    def __post_init__(self) -> None:
        if not isfinite(self.score) or not 0.0 <= self.score <= 1.0:
            raise ValueError("ML risk score must be finite and between 0 and 1")
        if not isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("ML confidence must be finite and between 0 and 1")
        if not self.model_id or len(self.model_id) > 128:
            raise ValueError("ML model_id must be a non-empty identifier")


class RiskModel(Protocol):
    def predict(self, frame: SensorFrame) -> ModelPrediction | None: ...


class DisabledRiskModel:
    """Explicit fallback when no reviewed model artifact can be loaded."""

    def predict(self, frame: SensorFrame) -> None:
        del frame
        return None


class LogisticRiskModel:
    def __init__(self, artifact: dict[str, object]) -> None:
        if artifact.get("feature_order") != list(FEATURE_ORDER):
            raise ValueError("model artifact feature order is incompatible")
        coefficients = artifact.get("coefficients")
        if not isinstance(coefficients, list) or len(coefficients) != len(FEATURE_ORDER) + 1:
            raise ValueError("model artifact has invalid coefficients")
        if any(not isinstance(value, (int, float)) or not isfinite(value) for value in coefficients):
            raise ValueError("model artifact contains invalid coefficients")
        model_id = artifact.get("model_id")
        if not isinstance(model_id, str) or not model_id.startswith("synthetic-logistic-"):
            raise ValueError("model artifact is not an identified synthetic demo model")
        self._coefficients = [float(value) for value in coefficients]
        self.model_id = model_id

    @classmethod
    def from_artifact(cls, artifact: dict[str, object]) -> LogisticRiskModel:
        return cls(artifact)

    def predict(self, frame: SensorFrame) -> ModelPrediction:
        features = _features(frame)
        linear = self._coefficients[0] + sum(
            weight * feature for weight, feature in zip(self._coefficients[1:], features, strict=True)
        )
        score = _sigmoid(linear)
        # Distance from the decision midpoint is a model confidence indicator,
        # not a calibrated probability or safety guarantee.
        confidence = min(1.0, abs(score - 0.5) * 2.0)
        return ModelPrediction(score=score, confidence=confidence, model_id=self.model_id)


class MachineLearningRiskAgent:
    name = "ml_advisory"

    def __init__(self, model: RiskModel | None = None) -> None:
        self._model = model if model is not None else load_demo_model()

    def assess(self, frame: SensorFrame) -> RiskEvidence | None:
        prediction = self._model.predict(frame)
        if prediction is None:
            return None
        return RiskEvidence(
            source=self.name,
            score=prediction.score,
            explanation=(
                f"synthetic model {prediction.model_id}; advisory confidence "
                f"{prediction.confidence:.2f}; not trained on real crash data"
            ),
        )


def load_demo_model(path: Path = MODEL_PATH) -> RiskModel:
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(artifact, dict):
            return DisabledRiskModel()
        return LogisticRiskModel.from_artifact(artifact)
    except (OSError, json.JSONDecodeError, ValueError):
        return DisabledRiskModel()


def train_synthetic_model() -> dict[str, object]:
    """Fit/evaluate a reproducible model on a synthetic threshold rubric.

    Labels are generated from the prototype risk-feature threshold. They are
    not observations of crashes and cannot validate real-world safety.
    """
    rows: list[tuple[tuple[float, ...], float]] = []
    axes = (
        (0.0, 0.04, 0.2, 0.5, 0.8, 1.0),
        (0.0, 0.16, 0.5, 0.75, 1.0),
        (0.0, 0.2, 0.5, 0.8, 1.0),
        (0.0, 0.1, 0.25, 0.35),
    )
    for features in product(*axes):
        label = float(max(features[0], features[1], features[2]) >= 0.75)
        rows.append((tuple(float(value) for value in features), label))

    training = [(features, label) for index, (features, label) in enumerate(rows) if index % 5 != 0]
    validation = [(features, label) for index, (features, label) in enumerate(rows) if index % 5 == 0]
    coefficients = [0.0] * (len(FEATURE_ORDER) + 1)
    learning_rate = 0.4
    regularization = 0.002
    for _ in range(1200):
        gradients = [0.0] * len(coefficients)
        for features, label in training:
            probability = _sigmoid(coefficients[0] + sum(
                weight * feature for weight, feature in zip(coefficients[1:], features, strict=True)
            ))
            error = probability - label
            gradients[0] += error
            for index, feature in enumerate(features, start=1):
                gradients[index] += error * feature
        count = len(training)
        coefficients[0] -= learning_rate * gradients[0] / count
        for index in range(1, len(coefficients)):
            gradient = gradients[index] / count + regularization * coefficients[index]
            coefficients[index] -= learning_rate * gradient

    probabilities = [
        _sigmoid(coefficients[0] + sum(
            weight * feature for weight, feature in zip(coefficients[1:], features, strict=True)
        ))
        for features, _ in validation
    ]
    labels = [label for _, label in validation]
    accuracy = sum((score >= 0.5) == bool(label) for score, label in zip(probabilities, labels, strict=True)) / len(labels)
    brier_score = sum((score - label) ** 2 for score, label in zip(probabilities, labels, strict=True)) / len(labels)
    return {
        "model_id": "synthetic-logistic-v1",
        "feature_order": list(FEATURE_ORDER),
        "coefficients": coefficients,
        "training_samples": len(training),
        "validation_samples": len(validation),
        "validation_accuracy": accuracy,
        "validation_brier_score": brier_score,
        "dataset": "deterministic synthetic feature grid; no real vehicle or crash data",
        "label_rubric": "high-risk synthetic label if any GPS-uncertainty, lateral-dynamics, or yaw feature >= 0.75",
        "advisory_only": True,
    }


def _features(frame: SensorFrame) -> tuple[float, ...]:
    gps = frame.gps
    imu = frame.imu
    gps_age = _age_seconds(frame.observed_at, gps.observed_at)
    imu_age = _age_seconds(frame.observed_at, imu.observed_at)
    gps_uncertainty = min(gps.accuracy_m / 50.0, 0.8) if gps.valid and gps_age is not None and 0 <= gps_age <= 1 else 0.8
    if imu.valid and imu_age is not None and 0 <= imu_age <= 0.25:
        lateral = min(abs(imu.acceleration_y_mps2) / 12.0, 1.0)
        yaw = min(abs(imu.angular_rate_z_rps) / 2.5, 1.0)
    else:
        lateral = yaw = 0.8
    vision = min(max((item.confidence for item in frame.vision), default=0.0) * 0.35, 0.35)
    return gps_uncertainty, lateral, yaw, vision


def _age_seconds(reference: datetime, observed: datetime) -> float | None:
    try:
        return (reference - observed).total_seconds()
    except TypeError:
        return None


def _sigmoid(value: float) -> float:
    bounded = max(-40.0, min(40.0, value))
    return 1.0 / (1.0 + exp(-bounded))
