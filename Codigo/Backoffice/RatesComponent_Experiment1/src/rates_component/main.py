from rates_component import *

model = MockRatesModel()
component = RatesComponent(model)

# Obtener todas las valoraciones
print(component.get_rates())

# Obtener una valoración concreta
print(component.get_rate_by_id(1))

# Revisar una valoración
print(component.review_rate(1))
# True

# Descartar una valoración
print(component.discard_rate(2))
# True

# Consultar valoraciones pendientes
print(component.get_pending_rates())
# []

# Intentar revisar una valoración descartada
print(component.review_rate(2))
# False

# Intentar revisar una valoración inexistente
print(component.review_rate(99))
# False