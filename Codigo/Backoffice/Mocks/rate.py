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
    """Estados posibles del ciclo de vida de una valoración en el sistema."""

    PENDING = "pending"
    REVIEWED = "reviewed"
    DISCARDED = "discarded"


@dataclass
class Rate:
    """
    Valoración asociada a una regla, con una copia de sus pesos
    y el indicador de alerta emitida por el agente de IA Supervisión.
    """

    rule_id: UUID
    weights: dict[Attribute, float]
    id: UUID = field(default_factory=uuid4)
    status: RateStatus = RateStatus.PENDING
    discard_reason: str | None = None
    flagged_by_ai: bool = False
    ai_reason: str | None = None

    def __post_init__(self):
        """
        Valida la consistencia de tipos, pesos, estado, motivo de descarte
        e indicador de alerta de IA al instanciar la valoración.
        """
        if not isinstance(self.id, UUID) or not isinstance(self.rule_id, UUID):
            raise ValueError("Los identificadores deben ser UUID.")

        self.weights = dict(self.weights)
        self._validate_weights()
        self._validate_ai_flags()
        self._validate_status_and_reason()

    def _validate_weights(self) -> None:
        """Comprueba que haya al menos un atributo válido con peso numérico finito."""
        if not self.weights:
            raise ValueError("La valoración debe tener al menos un atributo.")

        for attribute, weight in self.weights.items():
            if not isinstance(attribute, Attribute):
                raise ValueError("Los atributos deben ser instancias de Attribute.")
            if (
                isinstance(weight, bool)
                or not isinstance(weight, (int, float))
                or not isfinite(weight)
            ):
                raise ValueError("Los pesos deben ser números finitos.")

    def _validate_ai_flags(self) -> None:
        """Valida los campos asociados al diagnóstico previo del agente de IA."""
        if not isinstance(self.flagged_by_ai, bool):
            raise ValueError("flagged_by_ai debe ser un valor booleano.")

        if self.ai_reason is not None and (
            not isinstance(self.ai_reason, str) or not self.ai_reason.strip()
        ):
            raise ValueError("ai_reason debe ser una cadena no vacía o None.")

    def _validate_status_and_reason(self) -> None:
        """Comprueba que el estado sea válido y coherente con el motivo de descarte."""
        self.status = RateStatus(self.status)
        if self.status == RateStatus.DISCARDED:
            if not isinstance(self.discard_reason, str) or not self.discard_reason.strip():
                raise ValueError("Una valoración descartada requiere un motivo.")
        elif self.discard_reason is not None:
            raise ValueError("Solo una valoración descartada puede tener motivo de descarte.")

    @classmethod
    def from_rule(
        cls,
        rule: Rule,
        *,
        flagged_by_ai: bool = False,
        ai_reason: str | None = None,
    ) -> "Rate":
        """
        Construye una valoración de ejemplo a partir de una Rule existente.

        Args:
            rule: Regla de referencia cuyos pesos se copian.
            flagged_by_ai: Indica si la IA ha marcado la valoración como inapropiada.
            ai_reason: Motivo de la alerta generada por la IA.

        Returns:
            Rate: Nueva instancia de valoración inicializada.
        """
        return cls(
            rule_id=rule.id,
            weights=rule.weights,
            flagged_by_ai=flagged_by_ai,
            ai_reason=ai_reason,
        )

    @property
    def score(self) -> float:
        """
        Calcula la media aritmética de todos los pesos de la valoración.

        Returns:
            float: Puntuación media sin redondeo adicional.
        """
        return float(mean(self.weights.values()))


class MockRatesAPI:
    """API en memoria para pruebas; simula la persistencia y transición de estados."""

    def __init__(self, rates: list[Rate]):
        """
        Inicializa la API simulada con una lista de valoraciones sin IDs duplicados.

        Args:
            rates: Lista inicial de instancias Rate.

        Raises:
            ValueError: Si existen identificadores de valoración duplicados.
        """
        self._rates: dict[UUID, Rate] = {}
        self._lock = Lock()
        for rate in rates:
            if rate.id in self._rates:
                raise ValueError("Identificador de valoración duplicado.")
            self._rates[rate.id] = replace(rate)

    def obtener_tabla_be_sos(self) -> list[Rate]:
        """
        Devuelve una copia segura de todas las valoraciones almacenadas.

        Returns:
            list[Rate]: Lista de copias de las valoraciones actuales.
        """
        with self._lock:
            return [replace(rate) for rate in self._rates.values()]

    def revisar_be_so(
        self,
        rate_id: UUID,
        *,
        status: RateStatus,
        expected_status: RateStatus,
        reason: str | None = None,
    ) -> bool:
        """
        Simula un descarte o revisión con comprobación atómica del estado anterior
        y verificación de que la valoración haya sido marcada previamente por la IA.

        Args:
            rate_id: Identificador UUID de la valoración.
            status: Nuevo estado solicitado.
            expected_status: Estado previo esperado para evitar condiciones de carrera.
            reason: Motivo obligatorio en caso de descarte.

        Returns:
            bool: True si la transición se aplicó correctamente; False en caso contrario.
        """
        with self._lock:
            rate = self._rates.get(rate_id)
            if rate is None or rate.status != expected_status:
                return False
            if status == RateStatus.DISCARDED and not rate.flagged_by_ai:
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
