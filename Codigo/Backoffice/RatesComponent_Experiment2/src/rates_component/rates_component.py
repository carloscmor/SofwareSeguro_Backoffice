"""Componente administrativo de valoraciones del BackOffice de BeSos."""

import logging
from dataclasses import dataclass, replace
from typing import Callable, Protocol
from uuid import UUID

from ../../
from .rate import Rate, RateStatus


logger = logging.getLogger(__name__)

READ_RATES = "rates:read"
REVIEW_RATES = "rates:review"
DISCARD_RATES = "rates:discard"


@dataclass(frozen=True)
class AdminSession:
    """Contexto entregado por el servicio de autenticación de confianza.

    No representa una credencial ni verifica identidades por sí mismo.
    """

    admin_id: str
    permissions: frozenset[str]
    role: str = "admin"


class RatesAPI(Protocol):
    """Contrato propuesto para un cliente de API_admin ya autenticado.

    La API real debe verificar la sesión y los permisos en el servidor.
    """

    def obtenerTablaBeSos(self) -> list[Rate]: ...

    def revisarBeSo(
        self, rate_id: UUID, *, status: RateStatus,
        expected_status: RateStatus, reason: str | None = None,
    ) -> bool: ...


class RatesAPIError(RuntimeError):
    """Fallo de comunicación o respuesta inválida del modelo."""


class RatesComponent:
    def __init__(
        self, api: RatesAPI,
        get_session: Callable[[], AdminSession | None],
    ):
        self._api = api
        self._get_session = get_session

    def _authorize(self, *permissions: str) -> AdminSession:
        session = self._get_session()
        if (not isinstance(session, AdminSession)
                or session.role != "admin"
                or not session.admin_id
                or not all(p in session.permissions for p in permissions)):
            logger.warning("Acceso no autorizado a RatesComponent: %s", permissions)
            raise PermissionError("Se requiere una sesión de administrador autorizada.")
        return session

    def _read_rates(self) -> list[Rate]:
        # Un reintento de lectura ante fallos transitorios de conexión.
        for attempt in range(2):
            try:
                result = self._api.obtenerTablaBeSos()
                break
            except (ConnectionError, TimeoutError) as exc:
                if attempt == 1:
                    logger.error("No se pudo consultar la API_admin.")
                    raise RatesAPIError("Modelo no disponible.") from exc
        # Validar y copiar los datos recibidos antes de devolverlos.
        try:
            if not isinstance(result, list) or not all(isinstance(r, Rate) for r in result):
                raise ValueError("Formato incorrecto de valoraciones.")
            rates = [replace(rate) for rate in result]
            if len({rate.id for rate in rates}) != len(rates):
                raise ValueError("Identificadores duplicados.")
            return rates
        except (ValueError, TypeError, OverflowError) as exc:
            logger.error("Respuesta de valoraciones inválida.")
            raise RatesAPIError("Respuesta inválida del modelo.") from exc

    def get_rates(self) -> list[Rate]:
        self._authorize(READ_RATES)
        return self._read_rates()

    def get_rate_by_id(self, rate_id: UUID) -> Rate | None:
        self._authorize(READ_RATES)
        self._validate_id(rate_id)
        return next((r for r in self._read_rates() if r.id == rate_id), None)

    def get_pending_rates(self) -> list[Rate]:
        return [r for r in self.get_rates() if r.status == RateStatus.PENDING]

    def review_rate(self, rate_id: UUID) -> bool:
        return self._change_status(rate_id, RateStatus.REVIEWED, REVIEW_RATES)

    def discard_rate(self, rate_id: UUID, reason: str) -> bool:
        return self._change_status(rate_id, RateStatus.DISCARDED, DISCARD_RATES, reason)

    @staticmethod
    def _validate_id(rate_id: UUID) -> None:
        if not isinstance(rate_id, UUID):
            raise ValueError("El identificador debe ser un UUID.")

    def _change_status(
        self, rate_id: UUID, status: RateStatus,
        permission: str, reason: str | None = None,
    ) -> bool:
        session = self._authorize(READ_RATES, permission)
        self._validate_id(rate_id)
        if status == RateStatus.DISCARDED:
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("Debe indicarse un motivo de descarte.")
            reason = reason.strip()

        rate = next((r for r in self._read_rates() if r.id == rate_id), None)
        allowed_previous = {
            RateStatus.REVIEWED: {RateStatus.PENDING},
            RateStatus.DISCARDED: {RateStatus.PENDING, RateStatus.REVIEWED},
        }
        if rate is None or rate.status not in allowed_previous[status]:
            logger.info("Operación rechazada: admin=%r rate=%s action=%s",
                        session.admin_id, rate_id, status.value)
            return False

        try:
            # El modelo debe comprobar expected_status de forma atómica.
            result = self._api.revisarBeSo(
                rate_id, status=status, expected_status=rate.status, reason=reason,
            )
        except (ConnectionError, TimeoutError) as exc:
            # No repetir automáticamente una escritura: pudo haberse aplicado.
            logger.error("Resultado desconocido: admin=%r rate=%s action=%s",
                         session.admin_id, rate_id, status.value)
            raise RatesAPIError("Resultado de la modificación desconocido; consulte la API.") from exc

        if not isinstance(result, bool):
            logger.error("Respuesta de escritura inválida: rate=%s", rate_id)
            raise RatesAPIError("Respuesta inválida; consulte el estado de la valoración.")

        logger.info("Operación administrativa: admin=%r rate=%s action=%s success=%s",
                    session.admin_id, rate_id, status.value, result)
        return result
