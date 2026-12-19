"""Implementación del componente para añadir una regla."""
"""Definición de reglas de valoración para categorías admitidas en BeSo."""

from decimal import Decimal


_CATEGORY_CRITERIA: dict[str, tuple[str, ...]] = {
    "comida": (
        "sabor_textura",
        "calidad_ingredientes",
        "sostenibilidad",
        "frescura_conservacion",
        "relacion_calidad_precio",
    ),
    "ropa": (
        "calidad_tejido_confeccion",
        "relacion_calidad_precio",
        "sostenibilidad",
        "estetica_fidelidad_visual",
        "facilidad_cuidado",
    ),
}


def add_rule(category: str) -> dict[str, Decimal]:
    """Genera una regla de pesos para una categoría BeSo conocida.

    Cada criterio tiene el mismo peso. Devuelve un diccionario nuevo
    en cada llamada para que los cambios del consumidor no afecten
    a otras reglas. Una categoría no admitida produce ValueError.
    """
    if not isinstance(category, str) or category not in _CATEGORY_CRITERIA:
        raise ValueError("Categoría BeSo no admitida")

    criteria = _CATEGORY_CRITERIA[category]
    weight = Decimal("1.0") / Decimal(len(criteria))
    return {criterion: weight for criterion in criteria}
