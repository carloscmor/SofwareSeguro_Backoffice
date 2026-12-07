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
    # CREATE - CREACIÓN DE REGLAS (Juan df)
    # ========================================================

    # TODO

    # ========================================================
    # READ - CONSULTA DE REGLAS (José)
    # ========================================================

    # TODO

    # ========================================================
    # UPDATE - ACTUALIZACIÓN DE REGLAS (Diego)
    # ========================================================

    # TODO

    # ========================================================
    # DELETE - ELIMINACIÓN DE REGLAS (Hugo)
    # ========================================================

    # TODO

    # ========================================================
    # ASSIGN - ASIGNACIÓN DE REGLAS A CATEGORÍAS (Carlos)
    # ========================================================

    # TODO

    # ========================================================
    # UNASSIGN - DESASIGNACIÓN DE REGLAS (sobra)
    # ========================================================

    # TODO


if __name__ == "__main__":
    unittest.main()