"""Mock del modelo de valoraciones BeSo y de su API administrativa."""

from dataclasses import dataclass, field, replace
from enum import Enum
from math import isfinite
from statistics import mean
from threading import Lock
from uuid import UUID, uuid4

from .attribute import Attribute
from .rule import Rule


class RateStatus(str, Enum):
    PENDING = "pending"
    REVIEWED = "reviewed"
    DISCARDED = "discarded"


@dataclass
class Rate:
    """Valoración asociada a una regla, con una copia de sus pesos."""

    rule_id: UUID
    weights: dict[Attribute, float]
    id: UUID = field(default_factory=uuid4)
    status: RateStatus = RateStatus.PENDING
    discard_reason: str | None = None

    def __post_init__(self):
        if not isinstance(self.id, UUID) or not isinstance(self.rule_id, UUID):
            raise ValueError("Los identificadores deben ser UUID.")

        self.weights = dict(self.weights)
        if not self.weights:
            raise ValueError("La valoración debe tener al menos un atributo.")

        for attribute, weight in self.weights.items():
            if not isinstance(attribute, Attribute):
                raise ValueError("Los atributos deben ser instancias de Attribute.")
            if (isinstance(weight, bool)
                    or not isinstance(weight, (int, float))
                    or not isfinite(weight)):
                raise ValueError("Los pesos deben ser números finitos.")

        self.status = RateStatus(self.status)
        if self.status == RateStatus.DISCARDED:
            if not isinstance(self.discard_reason, str) or not self.discard_reason.strip():
                raise ValueError("Una valoración descartada requiere un motivo.")
        elif self.discard_reason is not None:
            raise ValueError("Solo una valoración descartada puede tener motivo de descarte.")

    @classmethod
    def from_rule(cls, rule: Rule) -> "Rate":
        """Construye una valoración de ejemplo a partir de una Rule existente."""
        return cls(rule_id=rule.id, weights=rule.weights)

    @property
    def score(self) -> float:
        """Media aritmética de todos los pesos, sin redondeo ni ponderación extra."""
        return float(mean(self.weights.values()))


class MockRatesAPI:
    """API en memoria para pruebas; no autentica ni usa una BD real."""

    def __init__(self, rates: list[Rate]):
        self._rates: dict[UUID, Rate] = {}
        self._lock = Lock()
        for rate in rates:
            if rate.id in self._rates:
                raise ValueError("Identificador de valoración duplicado.")
            self._rates[rate.id] = replace(rate)

    def obtenerTablaBeSos(self) -> list[Rate]:
        with self._lock:
            return [replace(rate) for rate in self._rates.values()]

    def revisarBeSo(
        self, rate_id: UUID, *, status: RateStatus,
        expected_status: RateStatus, reason: str | None = None,
    ) -> bool:
        """Simula una revisión o descarte con comprobación del estado anterior."""
        with self._lock:
            rate = self._rates.get(rate_id)
            if rate is None or rate.status != expected_status:
                return False
            allowed = {
                RateStatus.PENDING: {RateStatus.REVIEWED, RateStatus.DISCARDED},
                RateStatus.REVIEWED: {RateStatus.DISCARDED},
                RateStatus.DISCARDED: set(),
            }
            status = RateStatus(status)
            if status not in allowed[rate.status]:
                return False
            self._rates[rate_id] = replace(rate, status=status, discard_reason=reason)
            return True
