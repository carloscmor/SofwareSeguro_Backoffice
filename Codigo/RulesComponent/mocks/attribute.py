from dataclasses import dataclass, field
from .category import Category

@dataclass(frozen=True)
class Attribute:
    """
    Representa un atributo evaluable asociado a una o varias categorías.
    """

    name: str

    categories: frozenset[Category] = field(
        default_factory=frozenset,
        compare=False
    )

    def __post_init__(self):
        # Permitimos recibir tanto un set como un frozenset.
        object.__setattr__(self, "categories", frozenset(self.categories))
