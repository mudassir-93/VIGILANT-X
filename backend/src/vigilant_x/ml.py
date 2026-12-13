"""Advisory ML risk port. No trained model is bundled or enabled."""

from dataclasses import dataclass
from typing import Protocol

from vigilant_x.schemas import RiskEvidence, SensorFrame


@dataclass(frozen=True)
class ModelPrediction:
    score: float
    confidence: float
    model_id: str

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("ML risk score must be between 0 and 1")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("ML confidence must be between 0 and 1")
        if not self.model_id or len(self.model_id) > 128:
            raise ValueError("ML model_id must be a non-empty identifier")


class RiskModel(Protocol):
    def predict(self, frame: SensorFrame) -> ModelPrediction | None: ...


class DisabledRiskModel:
    """Explicit placeholder that makes no prediction and claims no model run."""

    def predict(self, frame: SensorFrame) -> None:
        del frame
        return None


class MachineLearningRiskAgent:
    name = "ml_advisory"

    def __init__(self, model: RiskModel | None = None) -> None:
        self._model = model or DisabledRiskModel()

    def assess(self, frame: SensorFrame) -> RiskEvidence | None:
        prediction = self._model.predict(frame)
        if prediction is None:
            return None
        return RiskEvidence(
            source=self.name,
            score=prediction.score,
            explanation=(
                f"model {prediction.model_id}; advisory confidence "
                f"{prediction.confidence:.2f}"
            ),
        )
