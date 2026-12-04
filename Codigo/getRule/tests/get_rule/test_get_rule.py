"""Pruebas del componente para consultar una regla."""

import re
import unittest
from decimal import Decimal

from get_rule.get_rule import get_rule


class GetRuleTests(unittest.TestCase):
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

    def get_formula_terms(self, category):
        expression = get_rule(category)
        self.assertIsInstance(expression, str)

        label, separator, formula = expression.partition("=")
        self.assertTrue(separator, "La expresión debe asignarse a calificacion.")
        self.assertEqual(label.strip(), "calificacion")

        terms = []
        for term in formula.split("+"):
            attribute, multiplication, weight = term.partition("*")
            self.assertTrue(multiplication, "Cada criterio debe multiplicarse por su peso.")
            self.assertTrue(attribute.strip())
            self.assertTrue(weight.strip())
            terms.append((attribute.strip(), weight.strip()))
        return terms

    def test_food_returns_calificacion_formula(self):
        # La consulta de comida debe devolver texto asignado a calificacion.
        terms = self.get_formula_terms("comida")
        self.assertTrue(terms)

    def test_food_formula_includes_each_food_criterion(self):
        # La fórmula debe incluir los cinco criterios definidos para comida.
        terms = self.get_formula_terms("comida")
        self.assertEqual({attribute for attribute, _ in terms}, self.FOOD_ATTRIBUTES)

    def test_food_formula_has_five_weighted_terms(self):
        # Cada criterio de comida debe aparecer como un término ponderado.
        self.assertEqual(len(self.get_formula_terms("comida")), 5)

    def test_food_weights_are_decimal_numbers(self):
        # Los pesos de comida deben escribirse como números decimales.
        terms = self.get_formula_terms("comida")
        for _, weight in terms:
            with self.subTest(weight=weight):
                self.assertRegex(weight, re.compile(r"^\d+\.\d+$"))

    def test_food_criteria_have_distinct_weights(self):
        # Cada criterio de comida debe tener un peso distinto.
        terms = self.get_formula_terms("comida")
        weights = [Decimal(weight) for _, weight in terms]
        self.assertEqual(len(set(weights)), len(weights))

    def test_clothing_returns_calificacion_formula(self):
        # La consulta de ropa debe devolver texto asignado a calificacion.
        terms = self.get_formula_terms("ropa")
        self.assertTrue(terms)

    def test_clothing_formula_includes_each_clothing_criterion(self):
        # La fórmula debe incluir los cinco criterios definidos para ropa.
        terms = self.get_formula_terms("ropa")
        self.assertEqual({attribute for attribute, _ in terms}, self.CLOTHING_ATTRIBUTES)

    def test_clothing_formula_has_five_weighted_terms(self):
        # Cada criterio de ropa debe aparecer como un término ponderado.
        self.assertEqual(len(self.get_formula_terms("ropa")), 5)

    def test_clothing_weights_are_decimal_numbers(self):
        # Los pesos de ropa deben escribirse como números decimales.
        terms = self.get_formula_terms("ropa")
        for _, weight in terms:
            with self.subTest(weight=weight):
                self.assertRegex(weight, re.compile(r"^\d+\.\d+$"))

    def test_clothing_criteria_have_distinct_weights(self):
        # Cada criterio de ropa debe tener un peso distinto.
        terms = self.get_formula_terms("ropa")
        weights = [Decimal(weight) for _, weight in terms]
        self.assertEqual(len(set(weights)), len(weights))

    def test_rejects_unknown_or_injection_like_categories(self):
        # Una categoría no permitida no debe devolver una fórmula ni procesarse como código.
        for category in ("juguetes", "comida' OR '1'='1", "__import__('os').system('whoami')"):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    get_rule(category)


if __name__ == "__main__":
    unittest.main()
