from dataclasses import dataclass, field
from uuid import UUID, uuid4
from .attribute import Attribute

@dataclass
class Rule:
    """
    Representa una regla formada por atributos y sus pesos.
    """

    name: str
    weights: dict[Attribute, float]

    id: UUID = field(default_factory=uuid4)

    def __post_init__(self):
        # Creamos una copia del diccionario recibido.
        self.weights = dict(self.weights)
