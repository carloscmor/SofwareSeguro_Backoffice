from dataclasses import dataclass, field
import hashlib
import hmac
import json
from uuid import UUID, uuid4
from .attribute import Attribute


@dataclass
class Rule:
    """
    Representa una regla formada por atributos y sus pesos,
    protegida mediante un resumen criptográfico SHA-256 para garantizar su integridad.
    """

    name: str
    weights: dict[Attribute, float]
    id: UUID = field(default_factory=uuid4)
    integrity_hash: str = field(init=False)

    def __post_init__(self):
        """
        Inicializa una copia inmutable en estructura del diccionario de pesos
        y calcula el hash criptográfico inicial de la regla.
        """
        self.weights = dict(self.weights)
        self.integrity_hash = self.compute_hash()

    def compute_hash(self) -> str:
        """
        Calcula de forma determinista el resumen SHA-256 del estado de la regla
        (identificador, nombre y pares atributo-peso ordenados).

        Returns:
            str: Cadena hexadecimal con el digest SHA-256 de la regla.
        """
        ordered_weights = sorted(
            (attr.name, float(weight)) for attr, weight in self.weights.items()
        )
        payload = json.dumps(
            {
                "id": str(self.id),
                "name": self.name,
                "weights": ordered_weights,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def verify_integrity(self) -> bool:
        """
        Verifica mediante comparación en tiempo constante si el estado actual
        de la regla coincide con su hash de integridad original.

        Returns:
            bool: True si la regla no ha sido alterada; False en caso contrario.
        """
        if not isinstance(self.integrity_hash, str) or not self.integrity_hash:
            return False
        return hmac.compare_digest(self.integrity_hash, self.compute_hash())
