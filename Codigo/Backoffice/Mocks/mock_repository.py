from uuid import UUID
from .category import Category
from .rule import Rule


class MockRepository:
    """
    Simula el repositorio de reglas del sistema.
    Almacena las reglas y sus asignaciones a categorías verificando su integridad.
    """

    def __init__(self):
        """Inicializa las estructuras en memoria del repositorio simulado."""
        self._rules: dict[UUID, Rule] = {}
        # Relación: nombre de categoría -> ID de regla.
        self._category_rules: dict[str, UUID] = {}

    @staticmethod
    def _ensure_rule_integrity(rule: Rule) -> Rule:
        """
        Comprueba que la regla mantiene intacto su hash criptográfico.

        Args:
            rule: Instancia de Rule a verificar.

        Returns:
            Rule: La misma regla si su integridad es válida.

        Raises:
            ValueError: Si el contenido de la regla no coincide con su hash.
        """
        if not rule.verify_integrity():
            raise ValueError(
                f"Violación de integridad detectada en la regla con ID {rule.id}."
            )
        return rule

    # --------------------------------------------------
    # CRUD DE REGLAS
    # --------------------------------------------------

    def insert_rule(self, rule: Rule) -> Rule:
        """
        Almacena una nueva regla tras verificar su integridad.

        Args:
            rule: Regla a insertar en el repositorio.

        Returns:
            Rule: La regla almacenada.

        Raises:
            KeyError: Si ya existe una regla con el mismo identificador.
            ValueError: Si el hash de integridad de la regla es inválido.
        """
        self._ensure_rule_integrity(rule)
        if rule.id in self._rules:
            raise KeyError(f"Ya existe una regla con ID {rule.id}")

        self._rules[rule.id] = rule
        return rule

    def get_rule_by_id(self, rule_id: UUID) -> Rule | None:
        """
        Devuelve una regla por su identificador verificando su integridad.

        Args:
            rule_id: Identificador UUID de la regla.

        Returns:
            Rule | None: La regla encontrada o None si no existe.

        Raises:
            ValueError: Si la regla almacenada ha sido manipulada.
        """
        rule = self._rules.get(rule_id)
        if rule is None:
            return None
        return self._ensure_rule_integrity(rule)

    def get_all_rules(self) -> list[Rule]:
        """
        Devuelve todas las reglas almacenadas tras comprobar su integridad.

        Returns:
            list[Rule]: Lista con todas las reglas válidas del repositorio.

        Raises:
            ValueError: Si alguna regla almacenada presenta manipulación.
        """
        return [self._ensure_rule_integrity(rule) for rule in self._rules.values()]

    def find_rules_by_name(self, name: str) -> list[Rule]:
        """
        Busca reglas por su nombre exacto verificando su integridad.

        Args:
            name: Nombre exacto de la regla a buscar.

        Returns:
            list[Rule]: Lista de reglas que coinciden con el nombre.
        """
        return [
            self._ensure_rule_integrity(rule)
            for rule in self._rules.values()
            if rule.name == name
        ]

    def update_rule(self, rule: Rule) -> Rule:
        """
        Actualiza una regla existente verificando previamente su integridad.

        Args:
            rule: Regla con los nuevos valores y hash recalculado.

        Returns:
            Rule: La regla actualizada.

        Raises:
            KeyError: Si no existe una regla con ese identificador.
            ValueError: Si el hash de la regla es inválido.
        """
        self._ensure_rule_integrity(rule)
        if rule.id not in self._rules:
            raise KeyError(f"No existe la regla con ID {rule.id}")

        self._rules[rule.id] = rule
        return rule

    def delete_rule(self, rule_id: UUID) -> None:
        """
        Elimina una regla por su identificador.

        Args:
            rule_id: Identificador UUID de la regla a eliminar.

        Raises:
            KeyError: Si la regla no existe en el repositorio.
        """
        if rule_id not in self._rules:
            raise KeyError(f"No existe la regla con ID {rule_id}")

        del self._rules[rule_id]

    # --------------------------------------------------
    # ASIGNACIÓN DE REGLAS A CATEGORÍAS
    # --------------------------------------------------

    def assign_rule_to_category(
        self,
        category: Category,
        rule_id: UUID
    ) -> None:
        """
        Almacena la asignación de una regla a una categoría.

        Args:
            category: Categoría destino.
            rule_id: Identificador UUID de la regla a asignar.
        """
        self._category_rules[category.name] = rule_id

    def get_assigned_rule_id(
        self,
        category: Category
    ) -> UUID | None:
        """
        Devuelve el ID de la regla asignada a una categoría.

        Args:
            category: Categoría a consultar.

        Returns:
            UUID | None: Identificador de la regla asignada o None.
        """
        return self._category_rules.get(category.name)

    def get_rule_for_category(
        self,
        category: Category
    ) -> Rule | None:
        """
        Devuelve la regla asignada a una categoría verificando su integridad.

        Args:
            category: Categoría a consultar.

        Returns:
            Rule | None: Regla asignada o None si no tiene ninguna.
        """
        rule_id = self.get_assigned_rule_id(category)
        if rule_id is None:
            return None
        return self.get_rule_by_id(rule_id)

    def unassign_rule_from_category(
        self,
        category: Category
    ) -> bool:
        """
        Elimina la asignación de una categoría.

        Args:
            category: Categoría a desasignar.

        Returns:
            bool: True si existía una asignación y fue eliminada; False si no.
        """
        return self._category_rules.pop(category.name, None) is not None

    def is_rule_assigned(self, rule_id: UUID) -> bool:
        """
        Comprueba si una regla está asignada a alguna categoría.

        Args:
            rule_id: Identificador UUID de la regla.

        Returns:
            bool: True si está asignada al menos a una categoría.
        """
        return rule_id in self._category_rules.values()

    def get_assigned_category_names(self, rule_id: UUID) -> set[str]:
        """
        Devuelve los nombres de las categorías que utilizan una regla.

        Args:
            rule_id: Identificador UUID de la regla.

        Returns:
            set[str]: Conjunto con los nombres de las categorías asignadas.
        """
        return {
            category_name
            for category_name, assigned_rule_id in self._category_rules.items()
            if assigned_rule_id == rule_id
        }
