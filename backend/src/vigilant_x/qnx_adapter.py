"""QNX engine port and explicitly non-QNX local development mock."""

from typing import Literal, Protocol

from vigilant_x.risk import AdvisoryRiskEngine
from vigilant_x.schemas import AdapterMode, RiskAssessment, SensorFrame


class SafetyEngineAdapter(Protocol):
    mode: AdapterMode
    qnx_execution: bool

    def assess(self, frame: SensorFrame) -> RiskAssessment: ...


class MockSafetyEngineAdapter:
    """Host-only placeholder. This class does not execute QNX or claim safety."""

    mode: Literal["mock"] = "mock"
    qnx_execution: Literal[False] = False

    def __init__(self, risk_engine: AdvisoryRiskEngine | None = None) -> None:
        self._risk_engine = risk_engine or AdvisoryRiskEngine()

    def assess(self, frame: SensorFrame) -> RiskAssessment:
        return self._risk_engine.assess(frame)
