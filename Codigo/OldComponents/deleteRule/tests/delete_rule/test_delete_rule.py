"""Pruebas del componente para eliminar una regla."""
"""Pruebas funcionales y de seguridad del componente para eliminar una regla."""

import unittest
from decimal import Decimal

from delete_rule.delete_rule import delete_rule


class DeleteRuleTests(unittest.TestCase):
    def setUp(self):
        # Conjunto de reglas preexistentes para mantener cada test aislado.
        self.food_rule = {
            "sabor_textura": Decimal("0.2"),
            "calidad_ingredientes": Decimal("0.2"),
            "sostenibilidad": Decimal("0.2"),
            "frescura_conservacion": Decimal("0.2"),
            "relacion_calidad_precio": Decimal("0.2"),
        }
        self.clothing_rule = {
            "calidad_tejido_confeccion": Decimal("0.2"),
            "relacion_calidad_precio": Decimal("0.2"),
            "sostenibilidad": Decimal("0.2"),
            "estetica_fidelidad_visual": Decimal("0.2"),
            "facilidad_cuidado": Decimal("0.2"),
        }
        self.rules = {
            "comida": self.food_rule.copy(),
            "ropa": self.clothing_rule.copy(),
        }

    def test_delete_food_rule(self):
        # Debe poder eliminarse una regla existente de la categoría comida.
        delete_rule("comida", self.rules)
        self.assertNotIn("comida", self.rules)

    def test_delete_clothing_rule(self):
        # Debe poder eliminarse una regla existente de la categoría ropa.
        delete_rule("ropa", self.rules)
        self.assertNotIn("ropa", self.rules)

    def test_delete_rule_returns_deleted_rule(self):
        # Debe devolver la regla realmente eliminada.
        result = delete_rule("comida", self.rules)
        self.assertEqual(result, self.food_rule)

    def test_delete_rule_preserves_other_categories(self):
        # Eliminar una regla no debe alterar otras categorías.
        delete_rule("comida", self.rules)
        self.assertEqual(self.rules["ropa"], self.clothing_rule)
        self.assertEqual(len(self.rules), 1)

    def test_delete_rule_removes_all_criteria(self):
        # No deben quedar criterios huérfanos de la regla eliminada.
        delete_rule("comida", self.rules)
        self.assertNotIn("comida", self.rules)
        self.assertEqual(set(self.rules["ropa"]), set(self.clothing_rule))

    def test_rejects_nonexistent_rule(self):
        # No se debe confirmar una eliminación inexistente.
        with self.assertRaises(ValueError):
            delete_rule("comida", {"ropa": self.clothing_rule.copy()})

    def test_rejects_unknown_or_injection_like_categories(self):
        # Categorías desconocidas o entradas con apariencia de inyección.
        for category in (
            "juguetes",
            "comida' OR '1'='1",
            "__import__('os').system('whoami')",
        ):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    delete_rule(category, self.rules)

    def test_rejects_non_string_category(self):
        # La categoría debe ser una cadena válida.
        for category in (None, 42, ["comida"]):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    delete_rule(category, self.rules)

    def test_failed_deletion_does_not_modify_rules(self):
        # Una operación rechazada debe mantener el estado intacto.
        before = {name: criteria.copy() for name, criteria in self.rules.items()}
        with self.assertRaises(ValueError):
            delete_rule("comida' OR '1'='1", self.rules)
        self.assertEqual(self.rules, before)

    def test_cannot_delete_same_rule_twice(self):
        # Evita informar falsamente que una regla ya eliminada se ha borrado otra vez.
        delete_rule("comida", self.rules)
        with self.assertRaises(ValueError):
            delete_rule("comida", self.rules)
        self.assertEqual(self.rules, {"ropa": self.clothing_rule})


if __name__ == "__main__":
    unittest.main()
