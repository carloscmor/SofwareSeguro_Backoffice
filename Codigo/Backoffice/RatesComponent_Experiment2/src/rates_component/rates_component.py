"""Componente administrativo de valoraciones del BackOffice de BeSos."""

import logging
from dataclasses import dataclass, replace
from typing import Callable, Protocol
from uuid import UUID

from icontract import ensure, require

from Backoffice.Mocks.rate import Rate, RateStatus

logger = logging.getLogger(__name__)

READ_RATES = "rates:read"
DISCARD_RATES = "rates:discard"


@dataclass(frozen=True)
class AdminSession:
    """
    Contexto entregado por el servicio de autenticación de confianza.

    No representa una credencial ni verifica identidades por sí mismo.
    """

    admin_id: str
    permissions: frozenset[str]
    role: str = "admin"


class RatesAPI(Protocol):
    """
    Contrato propuesto para un cliente de API_admin ya autenticado.

    La API real debe verificar la sesión y los permisos en el servidor.
    """

    def obtener_tabla_be_sos(self) -> list[Rate]: ...

    def revisar_be_so(
        self,
        rate_id: UUID,
        *,
        status: RateStatus,
        expected_status: RateStatus,
        reason: str | None = None,
    ) -> bool: ...


class RatesAPIError(RuntimeError):
    """Fallo de comunicación o respuesta inválida del modelo."""


def _has_valid_session(
    get_session: Callable[[], AdminSession | None],
    *required_permissions: str,
) -> bool:
    """
    Comprueba si la sesión actual pertenece a un administrador activo
    con todos los permisos requeridos (Patrón: Privileged User Management).

    Args:
        get_session: Proveedor de la sesión administrativa activa.
        required_permissions: Permisos exigidos para la operación.

    Returns:
        bool: True si la sesión es válida y autorizada; False en caso contrario.
    """
    session = get_session()
    return bool(
        isinstance(session, AdminSession)
        and session.role == "admin"
        and isinstance(session.admin_id, str)
        and bool(session.admin_id.strip())
        and all(perm in session.permissions for perm in required_permissions)
    )


def _is_valid_discard_request(rate_id: object, reason: object) -> bool:
    """
    Valida que los parámetros de entrada para descartar una valoración
    sean un UUID válido y un motivo textual no vacío.

    Args:
        rate_id: Identificador candidato de la valoración.
        reason: Motivo textual del descarte.

    Returns:
        bool: True si ambos parámetros cumplen las restricciones.
    """
    return bool(
        isinstance(rate_id, UUID)
        and isinstance(reason, str)
        and bool(reason.strip())
    )


class RatesComponent:
    """
    Controlador administrativo encargado de la supervisión de valoraciones.

    Aplica el principio de privilegios mínimos (solo lectura y eliminación)
    y exige doble validación (notificación previa de IA + confirmación humana)
    antes de descartar cualquier valoración inapropiada.
    """

    def __init__(
        self,
        api: RatesAPI,
        get_session: Callable[[], AdminSession | None],
    ):
        """
        Inicializa el componente con el cliente de API y el proveedor de sesión.

        Args:
            api: Implementación del contrato RatesAPI (mock o cliente real).
            get_session: Función que devuelve la sesión actual del administrador.
        """
        self._api = api
        self._get_session = get_session

    def _authorize(self, *permissions: str) -> AdminSession:
        """
        Verifica y devuelve la sesión de administrador autorizada.

        Args:
            permissions: Permisos requeridos para ejecutar la acción.

        Returns:
            AdminSession: Sesión administrativa validada.

        Raises:
            PermissionError: Si la sesión es nula, inválida o carece de permisos.
        """
        session = self._get_session()
        if (
            not isinstance(session, AdminSession)
            or session.role != "admin"
            or not isinstance(session.admin_id, str)
            or not session.admin_id.strip()
            or not all(perm in session.permissions for perm in permissions)
        ):
            logger.warning("Acceso no autorizado a RatesComponent: %s", permissions)
            raise PermissionError("Se requiere una sesión de administrador autorizada.")
        return session

    def _read_rates(self) -> list[Rate]:
        """
        Consulta las valoraciones desde la API con un reintento ante fallos
        transitorios y valida la integridad estructural de la respuesta.

        Returns:
            list[Rate]: Lista de copias seguras de las valoraciones obtenidas.

        Raises:
            RatesAPIError: Si la API no responde o devuelve datos corruptos/duplicados.
        """
        result: list[Rate] = []
        for attempt in range(2):
            try:
                result = self._api.obtener_tabla_be_sos()
                break
            except (ConnectionError, TimeoutError) as exc:
                if attempt == 1:
                    logger.error("No se pudo consultar la API_admin.")
                    raise RatesAPIError("Modelo no disponible.") from exc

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

    @require(lambda self: _has_valid_session(self._get_session, READ_RATES))
    @ensure(
        lambda result: isinstance(result, list)
        and all(isinstance(r, Rate) for r in result)
    )
    def get_rates(self) -> list[Rate]:
        """
        Recupera todas las valoraciones registradas en el sistema.

        Returns:
            list[Rate]: Listado completo de valoraciones validadas.
        """
        self._authorize(READ_RATES)
        return self._read_rates()

    @require(
        lambda self, rate_id: _has_valid_session(self._get_session, READ_RATES)
        and isinstance(rate_id, UUID)
    )
    @ensure(lambda result, rate_id: result is None or result.id == rate_id)
    def get_rate_by_id(self, rate_id: UUID) -> Rate | None:
        """
        Busca una valoración específica por su identificador UUID.

        Args:
            rate_id: Identificador único de la valoración.

        Returns:
            Rate | None: La valoración encontrada o None si no existe.
        """
        self._authorize(READ_RATES)
        return next((r for r in self._read_rates() if r.id == rate_id), None)

    @require(lambda self: _has_valid_session(self._get_session, READ_RATES))
    @ensure(
        lambda result: isinstance(result, list)
        and all(r.status == RateStatus.PENDING for r in result)
    )
    def get_pending_rates(self) -> list[Rate]:
        """
        Filtra y devuelve únicamente las valoraciones en estado pendiente.

        Returns:
            list[Rate]: Lista de valoraciones pendientes de revisión.
        """
        return [r for r in self.get_rates() if r.status == RateStatus.PENDING]

    @require(lambda self: _has_valid_session(self._get_session, READ_RATES))
    @ensure(
        lambda result: isinstance(result, list)
        and all(r.flagged_by_ai is True for r in result)
    )
    def get_ai_flagged_rates(self) -> list[Rate]:
        """
        Devuelve las valoraciones notificadas como inapropiadas o anómalas
        por el agente de IA Supervisión.

        Returns:
            list[Rate]: Lista de valoraciones marcadas por la IA.
        """
        return [r for r in self.get_rates() if r.flagged_by_ai]

    @require(
        lambda self, rate_id, reason: _has_valid_session(
            self._get_session, READ_RATES, DISCARD_RATES
        )
        and _is_valid_discard_request(rate_id, reason)
    )
    @ensure(lambda result: isinstance(result, bool))
    def discard_rate(self, rate_id: UUID, reason: str) -> bool:
        """
        Elimina (descarta) una valoración únicamente si ha sido notificada
        previamente por el agente de IA Supervisión (flagged_by_ai=True)
        y aún no ha sido descartada.

        Args:
            rate_id: Identificador UUID de la valoración a descartar.
            reason: Justificación administrativa obligatoria del descarte.

        Returns:
            bool: True si se descartó correctamente; False si no existe,
                  no fue marcada por la IA o ya estaba descartada.

        Raises:
            RatesAPIError: Si ocurre un fallo de comunicación durante la escritura.
        """
        session = self._authorize(READ_RATES, DISCARD_RATES)
        clean_reason = reason.strip()

        rate = next((r for r in self._read_rates() if r.id == rate_id), None)
        allowed_previous = {RateStatus.PENDING, RateStatus.REVIEWED}

        if (
            rate is None
            or not rate.flagged_by_ai
            or rate.status not in allowed_previous
        ):
            logger.warning(
                "Descarte rechazado (no marcada por IA o estado inválido): admin=%r rate=%s",
                session.admin_id,
                rate_id,
            )
            return False

        try:
            result = self._api.revisar_be_so(
                rate_id,
                status=RateStatus.DISCARDED,
                expected_status=rate.status,
                reason=clean_reason,
            )
        except (ConnectionError, TimeoutError) as exc:
            logger.error(
                "Resultado desconocido al descartar: admin=%r rate=%s",
                session.admin_id,
                rate_id,
            )
            raise RatesAPIError(
                "Resultado de la modificación desconocido; consulte la API."
            ) from exc

        logger.info(
            "Valoración descartada tras alerta IA: admin=%r rate=%s success=%s",
            session.admin_id,
            rate_id,
            result,
        )
        return result

