from collections.abc import Mapping
from typing import Protocol
from uuid import UUID

from icontract import require, ensure
from mocks import Attribute, Category, Rule


# ============================================================
# INTERFAZ DEL REPOSITORIO
# ============================================================

class RuleRepository(Protocol):
    """
    Define las operaciones que RulesComponent necesita
    del repositorio del modelo.
    """

    def insert_rule(self, rule: Rule) -> Rule: ...
    def get_rule_by_id(self, rule_id: UUID) -> Rule | None: ...
    def get_all_rules(self) -> list[Rule]: ...
    def find_rules_by_name(self, name: str) -> list[Rule]: ...
    def update_rule(self, rule: Rule) -> Rule: ...
    def delete_rule(self, rule_id: UUID) -> None: ...

    def assign_rule_to_category(
        self, category: Category, rule_id: UUID
    ) -> None: ...

    def get_assigned_rule_id(self, category: Category) -> UUID | None: ...
    def unassign_rule_from_category(self, category: Category) -> bool: ...
    def is_rule_assigned(self, rule_id: UUID) -> bool: ...
    def get_assigned_category_names(self, rule_id: UUID) -> set[str]: ...


# ============================================================
# RULES COMPONENT
# ============================================================

class RulesComponent:
    """
    Controlador encargado de gestionar las reglas y sus
    asignaciones/desasignaciones a categorías.

    Las validaciones y garantías de seguridad pertenecen principalmente
    a este componente. El repositorio utilizado actúa como un mock que proporciona
    las operaciones de almacenamiento del modelo.
    """

    def __init__(self, repository: RuleRepository):
        self._repository = repository

    # ========================================================
    # CREATE
    # ========================================================




    
  
from collections.abc import Mapping
from decimal import Decimal
from math import isfinite
from uuid import uuid4
from typing import Protocol
from uuid import UUID

from icontract import require, ensure
from mocks import Attribute, Category, Rule


# ============================================================
# INTERFAZ DEL REPOSITORIO
# ============================================================

class RuleRepository(Protocol):
    """
    Define las operaciones que RulesComponent necesita
    del repositorio del modelo.
    """

    def insert_rule(self, rule: Rule) -> Rule: ...
    def get_rule_by_id(self, rule_id: UUID) -> Rule | None: ...
    def get_all_rules(self) -> list[Rule]: ...
    def find_rules_by_name(self, name: str) -> list[Rule]: ...
    def update_rule(self, rule: Rule) -> Rule: ...
    def delete_rule(self, rule_id: UUID) -> None: ...

    def assign_rule_to_category(
        self, category: Category, rule_id: UUID
    ) -> None: ...

    def get_assigned_rule_id(self, category: Category) -> UUID | None: ...
    def unassign_rule_from_category(self, category: Category) -> bool: ...
    def is_rule_assigned(self, rule_id: UUID) -> bool: ...
    def get_assigned_category_names(self, rule_id: UUID) -> set[str]: ...


# ============================================================
# RULES COMPONENT
# ============================================================

class RulesComponent:
    """
    Controlador encargado de gestionar las reglas y sus
    asignaciones/desasignaciones a categorías.

    Las validaciones y garantías de seguridad pertenecen principalmente
    a este componente. El repositorio utilizado actúa como un mock que proporciona
    las operaciones de almacenamiento del modelo.
    """

    def __init__(self, repository: RuleRepository):
        self._repository = repository

    # ========================================================
    # CREATE
    # ========================================================

    # REQUIRE: nombre no vacío, único, pesos válidos y al menos uno positivo.
    # La validación se realiza antes de modificar el repositorio.
    @require(
        lambda self, name, weights:
        isinstance(name, str)
        and bool(name.strip())
        and isinstance(weights, Mapping)
        and bool(weights)
        and all(isinstance(attribute, Attribute) for attribute in weights)
        and all(
            isinstance(weight, (int, float, Decimal))
            and not isinstance(weight, bool)
            and (
                weight.is_finite() if isinstance(weight, Decimal)
                else isfinite(weight)
            )
            and weight >= 0
            for weight in weights.values()
        )
        and any(weight > 0 for weight in weights.values())
        and not self._repository.find_rules_by_name(name.strip())
    )
    # ENSURE: regla creada con los datos pedidos, almacenada e identificador válido.
    @ensure(
        lambda self, name, weights, result:
        isinstance(result, Rule)
        and isinstance(result.id, UUID)
        and result.name == name.strip()
        and result.weights == dict(weights)
        and self._repository.get_rule_by_id(result.id) == result
        and len(self._repository.find_rules_by_name(name.strip())) == 1
    )
    def create_rule(
        self,
        name: str,
        weights: Mapping[Attribute, float]
    ) -> Rule:
        """Crea una regla validada y la almacena en el repositorio."""
        rule = Rule(id=uuid4(), name=name.strip(), weights=dict(weights))
        return self._repository.insert_rule(rule)
 
    # ========================================================
    # READ
    # ========================================================

    # REQUIRE: el identificador debe ser un UUID y corresponder a una regla existente.
    @require(
        lambda self, rule_id:
        isinstance(rule_id, UUID)
        and self._repository.get_rule_by_id(rule_id) is not None
    )
    # ENSURE: la regla devuelta corresponde al identificador solicitado.
    @ensure(lambda result, rule_id: result.id == rule_id)
    def get_rule(self, rule_id: UUID) -> Rule:

        return self._repository.get_rule_by_id(rule_id)

    # REQUIRE: nombre válido y correspondiente exactamente a una regla existente.
    @require(
        lambda self, name:
        isinstance(name, str)
        and bool(name.strip())
        and len(self._repository.find_rules_by_name(name.strip())) == 1
    )
    # ENSURE: la regla devuelta tiene el nombre solicitado.
    @ensure(lambda result, name: result.name == name.strip())
    def get_rule_by_name(self, name: str) -> Rule:

        rules = self._repository.find_rules_by_name(name.strip())
        return rules[0]
    
    # No necesita REQUIRE porque no recibe parámetros ni necesita condiciones previas para consultar las reglas.
    # ENSURE: se devuelve una lista que contiene únicamente reglas.
    @ensure(
        lambda result:
        isinstance(result, list)
        and all(isinstance(rule, Rule) for rule in result)
    )
    def get_all_rules(self) -> list[Rule]:

        return self._repository.get_all_rules()

    # ========================================================
    # UPDATE 
    # ========================================================

    # REQUIRE: la regla debe existir, el nuevo nombre y los pesos deben ser válidos, el nombre no puede pertenecer a otra regla,
    # todos los atributos deben ser compatibles con las categorías a las que ya está asignada la regla.
    @require(
        lambda: True
    )

    # ENSURE: se devuelve la misma regla (mismo ID), con los cambios guardados sin duplicar nombres.
    @ensure(
        lambda: True
    )
    def update_rule(
        self,
        rule_id: UUID,
        name: str,
        weights: Mapping[Attribute, float]
    ) -> Rule:

        # TODO

        raise NotImplementedError

    # ========================================================
    # DELETE
    # ========================================================

    # REQUIRE: la regla debe existir y no estar asignada a ninguna categoría.
    @require(
        lambda self, rule_id:
        isinstance(rule_id, UUID)
        and self._repository.get_rule_by_id(rule_id) is not None
        and not self._repository.is_rule_assigned(rule_id)
    )

    # ENSURE: la regla ya no existe en el repositorio y continúa sin estar asignada.
    @ensure(
        lambda self, rule_id:
        self._repository.get_rule_by_id(rule_id) is None
        and not self._repository.is_rule_assigned(rule_id)
    )
    def delete_rule(self, rule_id: UUID) -> None:

        self._repository.delete_rule(rule_id)

    # ========================================================
    # ASIGNACIÓN
    # ========================================================

    # REQUIRE: la categoría y la regla deben ser válidas, la regla debe existir, la categoría no debe tener otra regla
    # asignada y todos los atributos de la regla deben pertenecer a esa categoría.
    @require(
        lambda: True
    )

    # ENSURE: la categoría queda asignada a la regla indicada.
    @ensure(
        lambda: True
    )
    def assign_rule(self, category: Category, rule_id: UUID) -> None:

        # TODO

        raise NotImplementedError

    # ========================================================
    # DESASIGNACIÓN
    # ========================================================

    # REQUIRE: la categoría debe ser válida y tener actualmente una regla asignada.
    @require(
        lambda: True
    )

    # ENSURE: la categoría queda sin ninguna regla asignada.
    @ensure(
        lambda: True
    )
    def unassign_rule(self, category: Category) -> None:

        # TODO

        raise NotImplementedError
