"""Pruebas del componente para añadir una regla."""

import unittest
from decimal import Decimal

from add_rule.add_rule import add_rule


class AddRuleTests(unittest.TestCase):
    FOOD_ATTRIBUTES = {
        "sabor_textura",
        "calidad_ingredientes",
        "sostenibilidad",
        "frescura_conservacion",
        "relacion_calidad_precio",
    }
    CLOTHING_ATTRIBUTES = {
        "calidad_tejido_confeccion",
        "relacion_calidad_precio",
        "sostenibilidad",
        "estetica_fidelidad_visual",
        "facilidad_cuidado",
    }

    def test_add_food_rule(self):
        # Se debe poder añadir una regla para la categoría comida.
        result = add_rule("comida")
        self.assertIsNotNone(result)

    def test_add_clothing_rule(self):
        # Se debe poder añadir una regla para la categoría ropa.
        result = add_rule("ropa")
        self.assertIsNotNone(result)

    def test_food_rule_contains_all_criteria(self):
        # La regla de comida debe incluir todos sus criterios.
        result = add_rule("comida")
        self.assertEqual(set(result.keys()), self.FOOD_ATTRIBUTES)

    def test_clothing_rule_contains_all_criteria(self):
        # La regla de ropa debe incluir todos sus criterios.
        result = add_rule("ropa")
        self.assertEqual(set(result.keys()), self.CLOTHING_ATTRIBUTES)

    def test_food_rule_has_five_criteria(self):
        # La regla de comida debe contener cinco criterios.
        result = add_rule("comida")
        self.assertEqual(len(result), 5)

    def test_clothing_rule_has_five_criteria(self):
        # La regla de ropa debe contener cinco criterios.
        result = add_rule("ropa")
        self.assertEqual(len(result), 5)

    def test_food_rule_weights_are_decimal_numbers(self):
        # Los pesos de comida deben ser números decimales.
        result = add_rule("comida")
        for weight in result.values():
            with self.subTest(weight=weight):
                self.assertIsInstance(weight, Decimal)

    def test_clothing_rule_weights_are_decimal_numbers(self):
        # Los pesos de ropa deben ser números decimales.
        result = add_rule("ropa")
        for weight in result.values():
            with self.subTest(weight=weight):
                self.assertIsInstance(weight, Decimal)

    def test_food_rule_weights_sum_to_one(self):
        # La suma de los pesos de comida debe ser igual a uno.
        result = add_rule("comida")
        self.assertEqual(sum(result.values()), Decimal("1.0"))

    def test_clothing_rule_weights_sum_to_one(self):
        # La suma de los pesos de ropa debe ser igual a uno.
        result = add_rule("ropa")
        self.assertEqual(sum(result.values()), Decimal("1.0"))

    def test_rejects_unknown_or_injection_like_categories(self):
        # No se deben permitir categorías desconocidas ni entradas maliciosas.
        for category in (
            "juguetes",
            "comida' OR '1'='1",
            "__import__('os').system('whoami')",
        ):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    add_rule(category)


if __name__ == "__main__":
    unittest.main()
