from dataclasses import dataclass

@dataclass(frozen=True)
class Category:
    """
    Representa una categoría de productos o empresas.
    Su nombre identifica la categoría.
    """

    name: str
