"""Pruebas funcionales y de seguridad del componente para modificar una regla."""

import unittest
from decimal import Decimal

from modify_rule.modify_rule import modify_rule


class ModifyRuleTests(unittest.TestCase):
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
        # Necesarios para los test Modify
        self.new_food_rule = {
            "sabor_textura": Decimal("0.4"),
            "calidad_ingredientes": Decimal("0.2"),
            "sostenibilidad": Decimal("0.1"),
            "frescura_conservacion": Decimal("0.2"),
            "relacion_calidad_precio": Decimal("0.1"),
        }
        self.new_clothing_rule = {
            "calidad_tejido_confeccion": Decimal("0.3"),
            "relacion_calidad_precio": Decimal("0.3"),
            "sostenibilidad": Decimal("0.1"),
            "estetica_fidelidad_visual": Decimal("0.2"),
            "facilidad_cuidado": Decimal("0.1"),
        }

    def test_modify_food_rule(self):
        # Debe poder modificarse una regla existente de la categoría comida.
        modify_rule("comida", self.new_food_rule, self.rules)
        self.assertEqual(self.rules["comida"], self.new_food_rule)

    def test_modify_clothing_rule(self):
        # Debe poder modificarse una regla existente de la categoría ropa.
        modify_rule("ropa", self.new_clothing_rule, self.rules)
        self.assertEqual(self.rules["ropa"], self.new_clothing_rule)

    def test_modify_rule_returns_modified_rule(self):
        # Debe devolver la regla con los nuevos pesos.
        result = modify_rule("comida", self.new_food_rule, self.rules)
        self.assertEqual(result, self.new_food_rule)

    def test_modify_rule_preserves_other_categories(self):
        # Modificar una regla no debe alterar otras categorías.
        modify_rule("comida", self.new_food_rule, self.rules)
        self.assertEqual(self.rules["ropa"], self.clothing_rule)
        self.assertEqual(set(self.rules), {"comida", "ropa"})

    def test_rejects_nonexistent_rule(self):
        # No se debe modificar una regla que no existe.
        with self.assertRaises(ValueError):
            modify_rule(
                "comida", self.new_food_rule, {"ropa": self.clothing_rule.copy()}
            )

    def test_rejects_unknown_or_injection_like_categories(self):
        # Categorías desconocidas o entradas con apariencia de inyección.
        for category in (
            "juguetes",
            "comida' OR '1'='1",
            "__import__('os').system('whoami')",
        ):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    modify_rule(category, self.new_food_rule, self.rules)

    def test_rejects_non_string_category(self):
        # La categoría debe ser una cadena válida.
        for category in (None, 42, ["comida"]):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    modify_rule(category, self.new_food_rule, self.rules)

    def test_rejects_weights_not_summing_to_one(self):
        # Los pesos que no suman uno deben rechazarse.
        for value in (Decimal("0.5"), Decimal("0.3")):
            with self.subTest(sabor_textura=value):
                weights = self.new_food_rule.copy()
                weights["sabor_textura"] = value
                with self.assertRaises(ValueError):
                    modify_rule("comida", weights, self.rules)

    def test_rejects_negative_or_non_finite_weights(self):
        # Pesos negativos, NaN o infinito no son válidos.
        negative = self.new_food_rule.copy()
        negative.update(
            sabor_textura=Decimal("0.6"),
            calidad_ingredientes=Decimal("0.3"),
            sostenibilidad=Decimal("-0.1"),
            frescura_conservacion=Decimal("0.1"),
            relacion_calidad_precio=Decimal("0.1"),
        )
        cases = [negative]
        for bad in (Decimal("NaN"), Decimal("Infinity")):
            weights = self.new_food_rule.copy()
            weights["sabor_textura"] = bad
            cases.append(weights)
        for weights in cases:
            with self.subTest(weights=weights):
                with self.assertRaises(ValueError):
                    modify_rule("comida", weights, self.rules)

    def test_rejects_non_decimal_weights(self):
        # Los pesos deben ser Decimal: float, cadena, None y bool se rechazan.
        for bad in (0.4, "0.4", None, True):
            with self.subTest(weight=bad):
                weights = self.new_food_rule.copy()
                weights["sabor_textura"] = bad
                with self.assertRaises(ValueError):
                    modify_rule("comida", weights, self.rules)

    def test_rejects_missing_or_extra_criteria(self):
        # La regla debe tener exactamente los criterios de su categoría.
        missing = self.new_food_rule.copy()
        del missing["frescura_conservacion"]
        missing["sabor_textura"] = Decimal("0.6")  # la suma sigue siendo uno
        extra = self.new_food_rule.copy()
        extra["criterio_extra"] = Decimal("0")  # la suma sigue siendo uno
        for weights in (missing, extra):
            with self.subTest(weights=weights):
                with self.assertRaises(ValueError):
                    modify_rule("comida", weights, self.rules)

    def test_rejects_empty_or_non_dict_weights(self):
        # Los nuevos pesos deben ser un diccionario no vacío.
        for bad in ({}, None, 42, [Decimal("1.0")]):
            with self.subTest(weights=bad):
                with self.assertRaises(ValueError):
                    modify_rule("comida", bad, self.rules)

    def test_failed_modification_does_not_modify_rules(self):
        # Una operación rechazada debe mantener el estado intacto.
        before = {name: criteria.copy() for name, criteria in self.rules.items()}
        bad_weights = self.new_food_rule.copy()
        bad_weights["relacion_calidad_precio"] = "0.1"  # un solo peso inválido
        for category, weights in (
            ("comida' OR '1'='1", self.new_food_rule),
            ("comida", bad_weights),
        ):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    modify_rule(category, weights, self.rules)
                self.assertEqual(self.rules, before)


if __name__ == "__main__":
    unittest.main()
