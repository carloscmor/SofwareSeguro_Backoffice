from uuid import UUID
from .category import Category
from .rule import Rule

class MockRepository:
    """
    Simula el repositorio de reglas del sistema.
    Almacena las reglas y sus asignaciones a categorías.
    """

    def __init__(self):
        self._rules: dict[UUID, Rule] = {}

        # Relación: nombre de categoría -> ID de regla.
        self._category_rules: dict[str, UUID] = {}

    # --------------------------------------------------
    # CRUD DE REGLAS
    # --------------------------------------------------

    def insert_rule(self, rule: Rule) -> Rule:
        """Almacena una nueva regla."""

        if rule.id in self._rules:
            raise KeyError(f"Ya existe una regla con ID {rule.id}")

        self._rules[rule.id] = rule
        return rule

    def get_rule_by_id(self, rule_id: UUID) -> Rule | None:
        """Devuelve una regla por su identificador."""

        return self._rules.get(rule_id)

    def get_all_rules(self) -> list[Rule]:
        """Devuelve todas las reglas almacenadas."""

        return list(self._rules.values())

    def find_rules_by_name(self, name: str) -> list[Rule]:
        """Busca reglas por su nombre exacto."""

        return [
            rule for rule in self._rules.values()
            if rule.name == name
        ]

    def update_rule(self, rule: Rule) -> Rule:
        """Actualiza una regla existente."""

        if rule.id not in self._rules:
            raise KeyError(f"No existe la regla con ID {rule.id}")

        self._rules[rule.id] = rule
        return rule

    def delete_rule(self, rule_id: UUID) -> None:
        """Elimina una regla por su identificador."""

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
        """Almacena la asignación de una regla a una categoría."""

        self._category_rules[category.name] = rule_id

    def get_assigned_rule_id(
        self,
        category: Category
    ) -> UUID | None:
        """Devuelve el ID de la regla asignada a una categoría."""

        return self._category_rules.get(category.name)

    def get_rule_for_category(
        self,
        category: Category
    ) -> Rule | None:
        """Devuelve la regla asignada a una categoría."""

        rule_id = self.get_assigned_rule_id(category)

        if rule_id is None:
            return None

        return self.get_rule_by_id(rule_id)

    def unassign_rule_from_category(
        self,
        category: Category
    ) -> bool:
        """Elimina la asignación de una categoría."""

        return self._category_rules.pop(category.name, None) is not None

    def is_rule_assigned(self, rule_id: UUID) -> bool:
        """Comprueba si una regla está asignada a alguna categoría."""

        return rule_id in self._category_rules.values()

    def get_assigned_category_names(self, rule_id: UUID) -> set[str]:
        """Devuelve los nombres de las categorías que utilizan una regla."""

        return {
            category_name
            for category_name, assigned_rule_id in self._category_rules.items()
            if assigned_rule_id == rule_id
        }