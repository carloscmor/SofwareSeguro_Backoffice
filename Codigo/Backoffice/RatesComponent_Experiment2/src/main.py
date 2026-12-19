from Backoffice.Mocks.category import Category
from Backoffice.Mocks.attribute import Attribute
from Backoffice.Mocks.rule import Rule
from Backoffice.Mocks.rate import Rate, MockRatesAPI
from rates_component.rates_component import RatesComponent, AdminSession, READ_RATES, REVIEW_RATES, DISCARD_RATES


# Definición de categorías y atributos
category = Category("Productos alimenticios")

carbon = Attribute("Huella de carbono", {category})
energy = Attribute("Eficiencia energética", {category})
water = Attribute("Consumo de agua", {category})
waste = Attribute("Gestión de residuos", {category})

# Regla compatible con RulesComponent
rule = Rule(
    name="Sostenibilidad",
    weights={
        carbon: 8.0,
        energy: 6.0,
        water: 7.0,
        waste: 9.0
    }
)

# Mock de valoración
rate = Rate.from_rule(rule)

# Mock de API del Modelo
api = MockRatesAPI([rate])

# Simulación de una sesión administrativa
session = AdminSession(
    admin_id="admin-001",
    permissions=frozenset({
        READ_RATES,
        REVIEW_RATES,
        DISCARD_RATES
    })
)

component = RatesComponent(api, lambda: session)

# Obtener valoraciones
rates = component.get_rates()

# Consultar puntuación BeSo
print(rates[0].score)
# 7.5

# Revisar valoración
print(component.review_rate(rate.id))
# True

# Descartar valoración
print(component.discard_rate(
    rate.id,
    "Evidencias de manipulación de la valoración"
))
# True

# Consultar estado final
print(component.get_rate_by_id(rate.id).status.value)
# discarded