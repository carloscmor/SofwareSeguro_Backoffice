import unittest
from uuid import uuid4

from icontract.errors import ViolationError

from Backoffice.Mocks.attribute import Attribute
from Backoffice.Mocks.category import Category
from Backoffice.Mocks.rate import MockRatesAPI, Rate, RateStatus
from Backoffice.RatesComponent_Experiment2.src.rates_component.rates_component import (
    AdminSession,
    DISCARD_RATES,
    READ_RATES,
    RatesAPIError,
    RatesComponent,
)


class TestRatesComponent(unittest.TestCase):
    """Pruebas unitarias y de seguridad (STDD) para RatesComponent."""

    def setUp(self):
        """Inicializa atributos, valoraciones (normales y marcadas por IA), API mock y sesión."""
        self.comida = Category("comida")
        self.sabor = Attribute("sabor", {self.comida})
        self.calidad = Attribute("calidad", {self.comida})
        self.rule_id = uuid4()

        # Valoración legítima (NO marcada por IA -> NO debe poder eliminarse)
        self.rate_legit = Rate(
            rule_id=self.rule_id,
            weights={self.sabor: 0.8, self.calidad: 0.9},
            flagged_by_ai=False,
        )

        # Valoración inapropiada detectada por IA (SÍ puede eliminarse)
        self.rate_ai_flagged = Rate(
            rule_id=self.rule_id,
            weights={self.sabor: 0.1, self.calidad: 0.1},
            flagged_by_ai=True,
            ai_reason="Patrón de spam automatizado detectado",
        )

        self.api = MockRatesAPI([self.rate_legit, self.rate_ai_flagged])
        self.admin_session = AdminSession(
            admin_id="admin-01",
            permissions=frozenset({READ_RATES, DISCARD_RATES}),
            role="admin",
        )
        self.component = RatesComponent(self.api, lambda: self.admin_session)

    # ========================================================
    # READ - CONSULTA DE VALORACIONES
    # ========================================================

    def test_get_rates_returns_all_rates(self):
        """Debe devolver todas las valoraciones almacenadas en el modelo."""
        rates = self.component.get_rates()
        self.assertEqual(len(rates), 2)
        self.assertEqual(
            {r.id for r in rates},
            {self.rate_legit.id, self.rate_ai_flagged.id},
        )

    def test_get_rate_by_id_returns_matching_rate(self):
        """Debe recuperar una valoración existente por su UUID."""
        found = self.component.get_rate_by_id(self.rate_legit.id)
        self.assertEqual(found, self.rate_legit)

    def test_get_rate_by_id_returns_none_for_unknown_uuid(self):
        """Debe devolver None si el UUID no corresponde a ninguna valoración."""
        self.assertIsNone(self.component.get_rate_by_id(uuid4()))

    def test_get_rate_by_id_rejects_invalid_id_types(self):
        """Pasar un identificador que no sea UUID debe violar la precondición."""
        for bad_id in (None, "1234", 42, "' OR '1'='1"):
            with self.subTest(rate_id=bad_id):
                with self.assertRaises(ViolationError):
                    self.component.get_rate_by_id(bad_id)

    def test_get_pending_rates_filters_only_pending(self):
        """Debe devolver únicamente las valoraciones en estado PENDING."""
        pending = self.component.get_pending_rates()
        self.assertEqual(len(pending), 2)
        self.assertTrue(all(r.status == RateStatus.PENDING for r in pending))

    def test_get_ai_flagged_rates_returns_only_ai_alerts(self):
        """Debe filtrar exclusivamente las valoraciones marcadas por IA Supervisión."""
        flagged = self.component.get_ai_flagged_rates()
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0].id, self.rate_ai_flagged.id)

    # ========================================================
    # SECURITY (STDD) - PRIVILEGIOS MÍNIMOS Y CONTROL POR IA
    # ========================================================

    def test_discard_ai_flagged_rate_succeeds(self):
        """Un admin autorizado puede descartar una valoración marcada previamente por IA."""
        result = self.component.discard_rate(
            self.rate_ai_flagged.id,
            "Confirmada reseña spam tras alerta de IA Supervisión",
        )
        self.assertTrue(result)

        updated = self.component.get_rate_by_id(self.rate_ai_flagged.id)
        self.assertIsNotNone(updated)
        self.assertEqual(updated.status, RateStatus.DISCARDED)
        self.assertEqual(
            updated.discard_reason,
            "Confirmada reseña spam tras alerta de IA Supervisión",
        )

    def test_discard_non_ai_flagged_rate_is_blocked(self):
        """Un administrador NO puede eliminar una valoración legítima no notificada por IA."""
        result = self.component.discard_rate(
            self.rate_legit.id,
            "Intento de borrado arbitrario sin alerta de IA",
        )
        self.assertFalse(result)

        unchanged = self.component.get_rate_by_id(self.rate_legit.id)
        self.assertIsNotNone(unchanged)
        self.assertEqual(unchanged.status, RateStatus.PENDING)
        self.assertIsNone(unchanged.discard_reason)

    def test_discard_unknown_rate_returns_false(self):
        """Intentar descartar un UUID que no existe debe devolver False sin fallar."""
        result = self.component.discard_rate(uuid4(), "Valoración inexistente")
        self.assertFalse(result)

    def test_discard_already_discarded_rate_returns_false(self):
        """No se permite volver a descartar una valoración ya eliminada."""
        self.component.discard_rate(self.rate_ai_flagged.id, "Primer descarte válido")
        second_attempt = self.component.discard_rate(
            self.rate_ai_flagged.id,
            "Segundo intento duplicado",
        )
        self.assertFalse(second_attempt)

    def test_discard_rejects_empty_or_invalid_reason(self):
        """Descartar sin motivo válido debe violar el contrato @require."""
        for bad_reason in ("", "   ", None, 123):
            with self.subTest(reason=bad_reason):
                with self.assertRaises(ViolationError):
                    self.component.discard_rate(self.rate_ai_flagged.id, bad_reason)

    def test_discard_rejects_invalid_rate_id(self):
        """Descartar con un ID que no sea UUID debe violar el contrato @require."""
        for bad_id in (None, "uuid-falso", 999):
            with self.subTest(rate_id=bad_id):
                with self.assertRaises(ViolationError):
                    self.component.discard_rate(bad_id, "Motivo válido")

    # ========================================================
    # SECURITY (STDD) - CONTROL DE ACCESO Y SESIÓN
    # ========================================================

    def test_unauthenticated_or_unauthorized_session_blocked(self):
        """Usuarios sin sesión, sin rol admin o sin permisos son bloqueados por contrato."""
        read_only_session = AdminSession(
            admin_id="admin-readonly",
            permissions=frozenset({READ_RATES}),
            role="admin",
        )
        non_admin_session = AdminSession(
            admin_id="user-01",
            permissions=frozenset({READ_RATES, DISCARD_RATES}),
            role="user",
        )

        # Sin sesión
        no_session_comp = RatesComponent(self.api, lambda: None)
        with self.assertRaises(ViolationError):
            no_session_comp.get_rates()

        # Rol distinto de admin
        user_comp = RatesComponent(self.api, lambda: non_admin_session)
        with self.assertRaises(ViolationError):
            user_comp.get_rates()

        # Admin con permiso de lectura pero sin permiso de descarte
        ro_comp = RatesComponent(self.api, lambda: read_only_session)
        self.assertEqual(len(ro_comp.get_rates()), 2)
        with self.assertRaises(ViolationError):
            ro_comp.discard_rate(self.rate_ai_flagged.id, "Sin permiso de borrado")

    # ========================================================
    # RESILIENCIA Y VALIDACIÓN DE INTEGRIDAD DE API
    # ========================================================

    def test_api_connection_error_raises_rates_api_error(self):
        """Ante un fallo de conexión de la API simulada, debe lanzarse RatesAPIError."""
        class BrokenAPI:
            def obtener_tabla_be_sos(self):
                raise ConnectionError("Fallo de red simulado")

            def revisar_be_so(self, rate_id, *, status, expected_status, reason=None):
                raise ConnectionError("Fallo de red simulado")

        broken_comp = RatesComponent(BrokenAPI(), lambda: self.admin_session)
        with self.assertRaises(RatesAPIError):
            broken_comp.get_rates()

        # Error de red específicamente durante la operación de descarte
        class WriteBrokenAPI(MockRatesAPI):
            def revisar_be_so(self, rate_id, *, status, expected_status, reason=None):
                raise TimeoutError("Timeout en escritura simulado")

        write_broken_comp = RatesComponent(
            WriteBrokenAPI([self.rate_ai_flagged]),
            lambda: self.admin_session,
        )
        with self.assertRaises(RatesAPIError):
            write_broken_comp.discard_rate(self.rate_ai_flagged.id, "Motivo válido")

    def test_corrupted_api_payload_raises_rates_api_error(self):
        """Si la API devuelve datos corruptos o duplicados, debe detectarse y bloquearse."""
        class CorruptedAPI:
            def obtener_tabla_be_sos(self):
                return ["dato-corrupto"]

            def revisar_be_so(self, rate_id, *, status, expected_status, reason=None):
                return True

        corrupt_comp = RatesComponent(CorruptedAPI(), lambda: self.admin_session)
        with self.assertRaises(RatesAPIError):
            corrupt_comp.get_rates()


if __name__ == "__main__":
    unittest.main()
