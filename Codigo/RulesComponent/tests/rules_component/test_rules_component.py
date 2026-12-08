import unittest
from icontract.errors import ViolationError

from rules_component.rules_component import RulesComponent
from mocks.mock_repository import MockRepository
from mocks import Attribute, Category, Rule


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

    # TODO

    # ========================================================
    # UPDATE - ACTUALIZACIÓN DE REGLAS
    # ========================================================

    # TODO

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

    # TODO

    # ========================================================
    # UNASSIGN - DESASIGNACIÓN DE REGLAS
    # ========================================================

    # TODO


if __name__ == "__main__":
    unittest.main()
