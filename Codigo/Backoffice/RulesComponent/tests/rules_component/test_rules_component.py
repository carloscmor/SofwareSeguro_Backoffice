import unittest
from icontract.errors import ViolationError

from Backoffice.RulesComponent.src.rules_component.rules_component import RulesComponent
from Backoffice.Mocks.mock_repository import MockRepository
from Backoffice.Mocks.attribute import Attribute
from Backoffice.Mocks.category import Category
from Backoffice.Mocks.rule import Rule

class TestRulesComponent(unittest.TestCase):

    # ========================================================
    # PREPARACIÓN DE LAS PRUEBAS
    # ========================================================

    def setUp(self):
        # Inicializar repositorio y componente.
        self.repository = MockRepository()
        self.component = RulesComponent(self.repository)

        # Crear categorías.
        self.comida = Category("comida")
        self.ropa = Category("ropa")

        # Crear atributos y asociarlos a sus categorías.
        self.atributos = {
            "sabor_textura": Attribute(
                "sabor_textura", {self.comida}
            ),
            "calidad_ingredientes": Attribute(
                "calidad_ingredientes", {self.comida}
            ),
            "sostenibilidad": Attribute(
                "sostenibilidad", {self.comida, self.ropa}
            ),
            "frescura_conservacion": Attribute(
                "frescura_conservacion", {self.comida}
            ),
            "relacion_calidad_precio": Attribute(
                "relacion_calidad_precio", {self.comida, self.ropa}
            ),
            "calidad_tejido_confeccion": Attribute(
                "calidad_tejido_confeccion", {self.ropa}
            ),
            "estetica_fidelidad_visual": Attribute(
                "estetica_fidelidad_visual", {self.ropa}
            ),
            "facilidad_cuidado": Attribute(
                "facilidad_cuidado", {self.ropa}
            ),
        }

        # Atributos asociados a cada categoría.
        self.atributos_comida = (
            self.atributos["sabor_textura"],
            self.atributos["calidad_ingredientes"],
            self.atributos["sostenibilidad"],
            self.atributos["frescura_conservacion"],
            self.atributos["relacion_calidad_precio"],
        )

        self.atributos_ropa = (
            self.atributos["calidad_tejido_confeccion"],
            self.atributos["relacion_calidad_precio"],
            self.atributos["sostenibilidad"],
            self.atributos["estetica_fidelidad_visual"],
            self.atributos["facilidad_cuidado"],
        )

    # ========================================================
    # CREATE - CREACIÓN DE REGLAS
    # ========================================================

    
    def test_create_rule(self):
        # Se debe poder crear una regla correctamente.
        weights = {
            self.atributos["sabor_textura"]: 0.2,
            self.atributos["calidad_ingredientes"]: 0.2,
            self.atributos["sostenibilidad"]: 0.2,
            self.atributos["frescura_conservacion"]: 0.2,
            self.atributos["relacion_calidad_precio"]: 0.2,
        }

        result = self.component.create_rule("Regla comida", weights)

        self.assertIsInstance(result, Rule)
        self.assertEqual(result.name, "Regla comida")
        self.assertEqual(result.weights, weights)

    def test_create_rule_stores_rule_in_repository(self):
        # La regla creada debe quedar almacenada en el repositorio.
        weights = {
            self.atributos["sabor_textura"]: 0.5,
            self.atributos["calidad_ingredientes"]: 0.5,
        }

        result = self.component.create_rule("Regla comida", weights)

        stored_rule = self.repository.get_rule_by_id(result.id)

        self.assertIsNotNone(stored_rule)
        self.assertEqual(stored_rule, result)

    def test_create_rule_generates_unique_ids(self):
        # Cada regla creada debe tener un identificador diferente.
        weights = {
            self.atributos["sabor_textura"]: 1.0,
        }

        first_rule = self.component.create_rule("Regla 1", weights)
        second_rule = self.component.create_rule("Regla 2", weights)

        self.assertNotEqual(first_rule.id, second_rule.id)

    def test_create_rule_rejects_empty_name(self):
        # No se deben permitir nombres vacíos o formados por espacios.
        weights = {
            self.atributos["sabor_textura"]: 1.0,
        }

        for name in ("", "   "):
            with self.subTest(name=name):
                with self.assertRaises(ViolationError):
                    self.component.create_rule(name, weights)

    def test_create_rule_rejects_non_string_name(self):
        # El nombre de la regla debe ser una cadena.
        weights = {
            self.atributos["sabor_textura"]: 1.0,
        }

        for name in (None, 123, ["Regla"]):
            with self.subTest(name=name):
                with self.assertRaises(ViolationError):
                    self.component.create_rule(name, weights)

    def test_create_rule_rejects_empty_weights(self):
        # Una regla debe contener al menos un atributo.
        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla vacía", {})

    def test_create_rule_rejects_invalid_attributes(self):
        # Los atributos deben ser instancias de Attribute válidas.
        weights = {
            "sabor_textura": 1.0,
        }

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla inválida", weights)

    def test_create_rule_rejects_negative_weights(self):
        # Los pesos no pueden ser negativos.
        weights = {
            self.atributos["sabor_textura"]: -0.2,
            self.atributos["calidad_ingredientes"]: 1.2,
        }

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla negativa", weights)

    def test_create_rule_rejects_non_numeric_weights(self):
        # Los pesos deben ser valores numéricos.
        weights = {
            self.atributos["sabor_textura"]: "0.5",
            self.atributos["calidad_ingredientes"]: 0.5,
        }

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla no numérica", weights)

    def test_create_rule_rejects_non_finite_weights(self):
        # Los pesos deben ser valores numéricos finitos.
        for invalid_weight in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(weight=invalid_weight):
                weights = {
                    self.atributos["sabor_textura"]: invalid_weight,
                }

                with self.assertRaises(ViolationError):
                    self.component.create_rule("Regla no finita", weights)

    def test_create_rule_requires_at_least_one_positive_weight(self):
        # Al menos uno de los pesos debe ser mayor que cero.
        weights = {
            self.atributos["sabor_textura"]: 0.0,
            self.atributos["calidad_ingredientes"]: 0.0,
        }

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla sin peso positivo", weights)

    def test_create_rule_rejects_duplicate_names(self):
        # No se pueden crear dos reglas con el mismo nombre.
        weights = {
            self.atributos["sabor_textura"]: 1.0,
        }

        self.component.create_rule("Regla comida", weights)

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla comida", weights)

    def test_failed_creation_does_not_modify_repository(self):
        # Una creación rechazada no debe modificar el repositorio.
        weights = {
            self.atributos["sabor_textura"]: 1.0,
        }

        self.component.create_rule("Regla comida", weights)
        rules_before = self.repository.get_all_rules()

        with self.assertRaises(ViolationError):
            self.component.create_rule("Regla comida", weights)

        self.assertEqual(self.repository.get_all_rules(), rules_before)


    # ========================================================
    # READ - CONSULTA DE REGLAS
    # ========================================================

    def test_get_rule_returns_existing_rule(self):
        """Debe devolver la regla correspondiente a un UUID existente."""
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        fetched = self.component.get_rule(rule.id)
        self.assertEqual(fetched, rule)
        self.assertTrue(fetched.verify_integrity())

    def test_get_rule_rejects_nonexistent_or_invalid_id(self):
        """Consultar un UUID inexistente o tipo inválido debe violar la precondición."""
        from uuid import uuid4

        for bad_id in (uuid4(), None, "1234", 42):
            with self.subTest(rule_id=bad_id):
                with self.assertRaises(ViolationError):
                    self.component.get_rule(bad_id)

    def test_get_rule_by_name_returns_matching_rule(self):
        """Debe devolver la regla cuyo nombre coincide exactamente."""
        rule = self.component.create_rule(
            "Regla ropa", {self.atributos["calidad_tejido_confeccion"]: 1.0}
        )
        fetched = self.component.get_rule_by_name("  Regla ropa  ")
        self.assertEqual(fetched, rule)

    def test_get_rule_by_name_rejects_unknown_or_empty_name(self):
        """Buscar un nombre inexistente o vacío debe lanzar ViolationError."""
        for bad_name in ("", "   ", "Inexistente", None, 123):
            with self.subTest(name=bad_name):
                with self.assertRaises(ViolationError):
                    self.component.get_rule_by_name(bad_name)

    def test_get_all_rules_returns_all_stored_rules(self):
        """Debe devolver todas las reglas almacenadas en el repositorio."""
        r1 = self.component.create_rule("Regla 1", {self.atributos["sabor_textura"]: 1.0})
        r2 = self.component.create_rule("Regla 2", {self.atributos["facilidad_cuidado"]: 1.0})

        all_rules = self.component.get_all_rules()
        self.assertEqual(all_rules, [r1, r2])

    # ========================================================
    # SECURITY (STDD) - INTEGRIDAD SHA-256
    # ========================================================

    def test_tampered_rule_weights_detected_by_integrity_hash(self):
        """Si un atacante altera los pesos en memoria sin recalcular el hash, debe detectarse."""

        rule = self.component.create_rule(
            "Regla crítica", {self.atributos["sabor_textura"]: 1.0}
        )
        stored = self.repository._rules[rule.id]
        stored.weights[self.atributos["sabor_textura"]] = 999.0

        with self.assertRaises(ValueError):
            self.component.get_rule(rule.id)

    # ========================================================
    # UPDATE - ACTUALIZACIÓN DE REGLAS
    # ========================================================

    def test_update_rule_modifies_name_and_weights(self):
        # Debe poder modificarse una regla existente conservando su ID.
        initial_weights = {
            self.atributos["sabor_textura"]: 0.2,
            self.atributos["calidad_ingredientes"]: 0.2,
            self.atributos["sostenibilidad"]: 0.2,
            self.atributos["frescura_conservacion"]: 0.2,
            self.atributos["relacion_calidad_precio"]: 0.2,
        }
        new_weights = {
            self.atributos["sabor_textura"]: 0.4,
            self.atributos["calidad_ingredientes"]: 0.2,
            self.atributos["sostenibilidad"]: 0.1,
            self.atributos["frescura_conservacion"]: 0.2,
            self.atributos["relacion_calidad_precio"]: 0.1,
        }
        rule = self.component.create_rule("Regla comida", initial_weights)

        result = self.component.update_rule(rule.id, "Regla comida v2", new_weights)

        self.assertIsInstance(result, Rule)
        self.assertEqual(result.id, rule.id)
        self.assertEqual(result.name, "Regla comida v2")
        self.assertEqual(result.weights, new_weights)
        self.assertEqual(self.repository.get_rule_by_id(rule.id), result)

    def test_update_rule_allows_keeping_same_name(self):
        # Actualizar solo los pesos manteniendo el mismo nombre debe estar permitido.
        initial_weights = {self.atributos["calidad_tejido_confeccion"]: 1.0}
        new_weights = {
            self.atributos["calidad_tejido_confeccion"]: 0.6,
            self.atributos["facilidad_cuidado"]: 0.4,
        }
        rule = self.component.create_rule("Regla ropa", initial_weights)

        result = self.component.update_rule(rule.id, "Regla ropa", new_weights)

        self.assertEqual(result.id, rule.id)
        self.assertEqual(result.name, "Regla ropa")
        self.assertEqual(result.weights, new_weights)

    def test_update_rule_preserves_other_rules_and_assignments(self):
        # Modificar una regla no debe alterar otras reglas ni sus asignaciones.
        food_rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        clothing_rule = self.component.create_rule(
            "Regla ropa", {self.atributos["calidad_tejido_confeccion"]: 1.0}
        )
        self.component.assign_rule_to_category(self.comida, food_rule.id)
        self.component.assign_rule_to_category(self.ropa, clothing_rule.id)

        new_food_weights = {self.atributos["calidad_ingredientes"]: 1.0}
        self.component.update_rule(food_rule.id, "Regla comida nueva", new_food_weights)

        self.assertEqual(self.repository.get_rule_by_id(clothing_rule.id), clothing_rule)
        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), food_rule.id)
        self.assertEqual(self.repository.get_assigned_rule_id(self.ropa), clothing_rule.id)

    def test_update_rule_rejects_nonexistent_id(self):
        # No se debe modificar una regla que no existe en el repositorio.
        from uuid import uuid4

        weights = {self.atributos["sabor_textura"]: 1.0}
        with self.assertRaises(ViolationError):
            self.component.update_rule(uuid4(), "Regla inexistente", weights)

    def test_update_rule_rejects_invalid_id_types(self):
        # El identificador debe ser un UUID válido (se rechazan otros tipos o inyecciones).
        from uuid import uuid4

        weights = {self.atributos["sabor_textura"]: 1.0}
        for invalid_id in (
            None,
            42,
            str(uuid4()),
            ["comida"],
            "comida' OR '1'='1",
            "__import__('os').system('whoami')",
        ):
            with self.subTest(rule_id=invalid_id):
                with self.assertRaises(ViolationError):
                    self.component.update_rule(invalid_id, "Regla comida", weights)

    def test_update_rule_rejects_empty_or_non_string_name(self):
        # El nuevo nombre debe ser una cadena no vacía.
        weights = {self.atributos["sabor_textura"]: 1.0}
        rule = self.component.create_rule("Regla comida", weights)

        for invalid_name in ("", "   ", None, 42, ["Regla"]):
            with self.subTest(name=invalid_name):
                with self.assertRaises(ViolationError):
                    self.component.update_rule(rule.id, invalid_name, weights)

    def test_update_rule_rejects_duplicate_name(self):
        # No se puede renombrar una regla usando el nombre de otra ya existente.
        weights = {self.atributos["sabor_textura"]: 1.0}
        first_rule = self.component.create_rule("Regla 1", weights)
        self.component.create_rule("Regla 2", weights)

        with self.assertRaises(ViolationError):
            self.component.update_rule(first_rule.id, "Regla 2", weights)

    def test_update_rule_rejects_negative_or_non_finite_weights(self):
        # Pesos negativos, NaN o infinito no son válidos.
        from decimal import Decimal

        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        invalid_cases = (
            {
                self.atributos["sabor_textura"]: 0.6,
                self.atributos["sostenibilidad"]: -0.1,
            },
            {self.atributos["sabor_textura"]: float("nan")},
            {self.atributos["sabor_textura"]: float("inf")},
            {self.atributos["sabor_textura"]: float("-inf")},
            {self.atributos["sabor_textura"]: Decimal("NaN")},
            {self.atributos["sabor_textura"]: Decimal("Infinity")},
        )
        for weights in invalid_cases:
            with self.subTest(weights=weights):
                with self.assertRaises(ViolationError):
                    self.component.update_rule(rule.id, "Regla comida", weights)

    def test_update_rule_rejects_non_numeric_weights(self):
        # Los pesos deben ser numéricos: cadenas, None y bool se rechazan.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        for bad_weight in ("0.4", None, True, False):
            with self.subTest(weight=bad_weight):
                weights = {self.atributos["sabor_textura"]: bad_weight}
                with self.assertRaises(ViolationError):
                    self.component.update_rule(rule.id, "Regla comida", weights)

    def test_update_rule_requires_at_least_one_positive_weight(self):
        # Al menos un peso debe ser mayor que cero.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        weights = {
            self.atributos["sabor_textura"]: 0.0,
            self.atributos["calidad_ingredientes"]: 0.0,
        }
        with self.assertRaises(ViolationError):
            self.component.update_rule(rule.id, "Regla comida", weights)

    def test_update_rule_rejects_empty_or_non_mapping_weights(self):
        # Los nuevos pesos deben ser un diccionario/Mapping no vacío.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        for bad_weights in ({}, None, 42, [1.0]):
            with self.subTest(weights=bad_weights):
                with self.assertRaises(ViolationError):
                    self.component.update_rule(rule.id, "Regla comida", bad_weights)

    def test_update_rule_rejects_invalid_attributes(self):
        # Las claves de los pesos deben ser instancias válidas de Attribute.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        with self.assertRaises(ViolationError):
            self.component.update_rule(rule.id, "Regla comida", {"sabor_textura": 1.0})

    def test_update_rule_rejects_incompatible_attributes_for_assigned_category(self):
        # Si la regla está asignada, todos los nuevos atributos deben ser compatibles con sus categorías.
        rule = self.component.create_rule(
            "Regla sostenible", {self.atributos["sostenibilidad"]: 1.0}
        )
        self.component.assign_rule_to_category(self.comida, rule.id)

        incompatible_weights = {
            self.atributos["sostenibilidad"]: 0.5,
            self.atributos["calidad_tejido_confeccion"]: 0.5,
        }
        with self.assertRaises(ViolationError):
            self.component.update_rule(rule.id, "Regla sostenible", incompatible_weights)

    def test_failed_update_does_not_modify_repository(self):
        # Una actualización rechazada debe mantener el repositorio intacto.
        original_weights = {self.atributos["sabor_textura"]: 1.0}
        rule = self.component.create_rule("Regla comida", original_weights)
        self.component.create_rule("Otra regla", original_weights)
        self.component.assign_rule_to_category(self.comida, rule.id)

        rules_before = [
            (r.id, r.name, r.weights.copy()) for r in self.repository.get_all_rules()
        ]

        invalid_calls = (
            ("comida' OR '1'='1", "Regla comida", original_weights),
            (rule.id, "Otra regla", original_weights),
            (rule.id, "Regla comida", {self.atributos["sabor_textura"]: "0.1"}),
            (rule.id, "Regla comida", {self.atributos["calidad_tejido_confeccion"]: 1.0}),
        )
        for bad_id, bad_name, bad_weights in invalid_calls:
            with self.subTest(rule_id=bad_id, name=bad_name, weights=bad_weights):
                with self.assertRaises(ViolationError):
                    self.component.update_rule(bad_id, bad_name, bad_weights)
                rules_after = [
                    (r.id, r.name, r.weights.copy())
                    for r in self.repository.get_all_rules()
                ]
                self.assertEqual(rules_after, rules_before)

    # ========================================================
    # DELETE - ELIMINACIÓN DE REGLAS
    # ========================================================

    def test_delete_rule_removes_rule_from_repository(self):
        # Una regla existente y no asignada se elimina correctamente.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )

        result = self.component.delete_rule(rule.id)

        self.assertIsNone(result)
        self.assertIsNone(self.repository.get_rule_by_id(rule.id))
        self.assertNotIn(rule, self.repository.get_all_rules())

    def test_delete_rule_preserves_other_rules(self):
        # El borrado no puede afectar a otras reglas del repositorio.
        first = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        second = self.component.create_rule(
            "Regla ropa", {self.atributos["calidad_tejido_confeccion"]: 1.0}
        )

        self.component.delete_rule(first.id)

        self.assertIsNone(self.repository.get_rule_by_id(first.id))
        self.assertEqual(self.repository.get_rule_by_id(second.id), second)
        self.assertEqual(self.repository.get_all_rules(), [second])

    def test_delete_rule_rejects_nonexistent_id(self):
        # Un UUID sin regla asociada viola la precondición.
        from uuid import uuid4

        rules_before = self.repository.get_all_rules()
        with self.assertRaises(ViolationError):
            self.component.delete_rule(uuid4())
        self.assertEqual(self.repository.get_all_rules(), rules_before)

    def test_delete_rule_rejects_invalid_id_types(self):
        # La operación exige un UUID, no cadenas ni otros tipos.
        from uuid import uuid4

        for invalid_id in (None, 123, str(uuid4()), "' OR '1'='1"):
            with self.subTest(rule_id=invalid_id):
                with self.assertRaises(ViolationError):
                    self.component.delete_rule(invalid_id)

    def test_delete_rule_rejects_already_deleted_rule(self):
        # No se debe aceptar una segunda eliminación del mismo UUID.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        self.component.delete_rule(rule.id)

        with self.assertRaises(ViolationError):
            self.component.delete_rule(rule.id)
        self.assertIsNone(self.repository.get_rule_by_id(rule.id))

    def test_delete_rule_rejects_assigned_rule(self):
        # Una regla asignada a una categoría no puede eliminarse.
        rule = self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        self.repository.assign_rule_to_category(self.comida, rule.id)

        with self.assertRaises(ViolationError):
            self.component.delete_rule(rule.id)
        self.assertEqual(self.repository.get_rule_by_id(rule.id), rule)
        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), rule.id)

    def test_failed_delete_does_not_modify_repository(self):
        # Fallar la precondición no debe alterar ninguna regla.
        from uuid import uuid4

        self.component.create_rule(
            "Regla comida", {self.atributos["sabor_textura"]: 1.0}
        )
        rules_before = self.repository.get_all_rules()

        with self.assertRaises(ViolationError):
            self.component.delete_rule(uuid4())
        self.assertEqual(self.repository.get_all_rules(), rules_before)

    # ========================================================
    # ASSIGN - ASIGNACIÓN DE REGLAS A CATEGORÍAS
    # ========================================================

    def test_assign_rule_to_category(self):
        # Es posible asignar una regla a una categoría.
        weights = {
            self.atributos["sabor_textura"]: 0.5,
            self.atributos["calidad_ingredientes"]: 0.5,
        }
        rule = self.component.create_rule("Regla comida", weights)

        self.component.assign_rule_to_category(self.comida, rule.id)

        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), rule.id)
        self.assertTrue(self.repository.is_rule_assigned(rule.id))
        self.assertIn("comida", self.repository.get_assigned_category_names(rule.id))

    def test_assign_rule_with_shared_attributes_to_both_categories(self):
        # Una regla con atributos compartidos puede asignarse a varias categorías.
        weights = {
            self.atributos["sostenibilidad"]: 0.6,
            self.atributos["relacion_calidad_precio"]: 0.4,
        }
        rule = self.component.create_rule("Regla sostenible global", weights)

        self.component.assign_rule_to_category(self.comida, rule.id)
        self.component.assign_rule_to_category(self.ropa, rule.id)

        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), rule.id)
        self.assertEqual(self.repository.get_assigned_rule_id(self.ropa), rule.id)
        self.assertEqual(
            self.repository.get_assigned_category_names(rule.id),
            {"comida", "ropa"},
        )

    def test_assign_rule_replaces_previous_rule_in_category(self):
        # Asignar una nueva regla a una categoría sustituye la regla anterior.
        weights_1 = {self.atributos["sabor_textura"]: 1.0}
        weights_2 = {self.atributos["calidad_ingredientes"]: 1.0}

        rule_1 = self.component.create_rule("Regla comida 1", weights_1)
        rule_2 = self.component.create_rule("Regla comida 2", weights_2)

        self.component.assign_rule_to_category(self.comida, rule_1.id)
        self.component.assign_rule_to_category(self.comida, rule_2.id)

        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), rule_2.id)
        self.assertFalse(self.repository.is_rule_assigned(rule_1.id))
        self.assertTrue(self.repository.is_rule_assigned(rule_2.id))

    def test_assign_rule_rejects_incompatible_attributes(self):
        # No se puede asignar una regla con atributos de una categoría a otra distinta.
        weights = {
            self.atributos["sabor_textura"]: 0.5,
            self.atributos["sostenibilidad"]: 0.5,
        }
        rule = self.component.create_rule("Regla comida", weights)

        with self.assertRaises(ViolationError):
            self.component.assign_rule_to_category(self.ropa, rule.id)

    def test_assign_rule_rejects_non_existent_rule_id(self):
        # No se puede asignar un identificador que no corresponde a ninguna regla almacenada.
        from uuid import uuid4

        with self.assertRaises(ViolationError):
            self.component.assign_rule_to_category(self.comida, uuid4())

    def test_assign_rule_rejects_invalid_rule_id(self):
        # El identificador ha de ser de tipo UUID.
        for invalid_id in (None, "", "1234", 1234):
            with self.subTest(rule_id=invalid_id):
                with self.assertRaises(ViolationError):
                    self.component.assign_rule_to_category(self.comida, invalid_id)

    def test_assign_rule_rejects_invalid_category(self):
        # La categoría ha de ser una instancia de Category.
        weights = {self.atributos["sabor_textura"]: 1.0}
        rule = self.component.create_rule("Regla comida", weights)

        for invalid_category in (None, "comida", 123, ["comida"]):
            with self.subTest(category=invalid_category):
                with self.assertRaises(ViolationError):
                    self.component.assign_rule_to_category(invalid_category, rule.id)

    def test_failed_assignment_does_not_modify_repository(self):
        # Una asignación rechazada no debe alterar las asignaciones existentes.
        weights_comida = {self.atributos["sabor_textura"]: 1.0}
        weights_ropa = {self.atributos["calidad_tejido_confeccion"]: 1.0}

        rule_comida = self.component.create_rule("Regla comida", weights_comida)
        rule_ropa = self.component.create_rule("Regla ropa", weights_ropa)

        self.component.assign_rule_to_category(self.comida, rule_comida.id)

        with self.assertRaises(ViolationError):
            self.component.assign_rule_to_category(self.comida, rule_ropa.id)

        self.assertEqual(self.repository.get_assigned_rule_id(self.comida), rule_comida.id)
        self.assertFalse(self.repository.is_rule_assigned(rule_ropa.id))

    # ========================================================
    # UNASSIGN - DESASIGNACIÓN DE REGLAS
    # ========================================================

    def test_unassign_rule_from_category(self):
        # Es posible quitar la asignación de categoría de una regla.
        weights = {self.atributos["sabor_textura"]: 1.0}
        rule = self.component.create_rule("Regla comida", weights)
        self.component.assign_rule_to_category(self.comida, rule.id)

        result = self.component.unassign_rule_from_category(self.comida)

        self.assertTrue(result)
        self.assertIsNone(self.repository.get_assigned_rule_id(self.comida))
        self.assertFalse(self.repository.is_rule_assigned(rule.id))
        self.assertEqual(self.repository.get_assigned_category_names(rule.id), set())

    def test_unassign_rule_rejects_category_without_assigned_rule(self):
        # No es posible desasignar una categoría que no tiene una regla asociada.
        with self.assertRaises(ViolationError):
            self.component.unassign_rule_from_category(self.comida)

    def test_unassign_rule_rejects_invalid_category(self):
        # La categoría ha de ser una instancia de Category.
        for invalid_category in (None, "comida", 123, ["comida"]):
            with self.subTest(category=invalid_category):
                with self.assertRaises(ViolationError):
                    self.component.unassign_rule_from_category(invalid_category)

if __name__ == "__main__":
    unittest.main()
