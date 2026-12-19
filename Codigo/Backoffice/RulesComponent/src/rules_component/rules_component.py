from typing import Protocol, Mapping
from uuid import UUID

from icontract import require, ensure
from Backoffice.Mocks.attribute import Attribute
from Backoffice.Mocks.category import Category
from Backoffice.Mocks.rule import Rule

from decimal import Decimal
from math import isfinite
from uuid import uuid4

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
# FUNCIONES AUXILIARES DE VALIDACIÓN
# ============================================================

def _can_assign_rule(
    repository: RuleRepository,
    category: object,
    rule_id: object,
) -> bool:
    if not isinstance(category, Category):
        return False
    if not isinstance(category.name, str) or not category.name.strip():
        return False
    if not isinstance(rule_id, UUID):
        return False

    rule = repository.get_rule_by_id(rule_id)
    if rule is None or not rule.weights:
        return False

    return all(category in attribute.categories for attribute in rule.weights)


def _can_unassign_rule(
    repository: RuleRepository,
    category: object,
) -> bool:
    if not isinstance(category, Category):
        return False
    if not isinstance(category.name, str) or not category.name.strip():
        return False

    return repository.get_assigned_rule_id(category) is not None

def _can_create_rule(
    repository: RuleRepository,
    name: object,
    weights: object,
) -> bool:
    if not isinstance(name, str) or not name.strip():
        return False
    if not isinstance(weights, Mapping) or not weights:
        return False

    has_valid_attrs = all(isinstance(attribute, Attribute) for attribute in weights)
    if not (has_valid_attrs and _has_valid_weights(weights)):
        return False

    return not repository.find_rules_by_name(name.strip())

def _can_update_rule(
    repository: RuleRepository,
    rule_id: object,
    name: object,
    weights: object,
) -> bool:
    """
    Evalúa si es posible actualizar una regla comprodando varias condiciones:
        *Los tipos de datos de entradas son los esperados (identificador de regla UUID, los pesos son correctos...)
        *La regla no estaba almacenada previamente.
        *Los atributos incluidos pertenecen al conjunto de categorías asociadas a la regla.

    Args:
        repository: Repositorio de almacenamiento de reglas
        rule_id: identificador UUID de regla.
        name: nombre de regla.
        weights: parámetros de la regla con la ponderación que presenta.

    Returns: Devuelve True en caso de ser válida.

    """
    assigned_categories = (
        repository.get_assigned_category_names(rule_id)
        if isinstance(rule_id, UUID)
        else set()
    )

    return bool(
        isinstance(rule_id, UUID)
        and repository.get_rule_by_id(rule_id) is not None
        and isinstance(name, str)
        and bool(name.strip())
        and isinstance(weights, Mapping)
        and bool(weights)
        and all(
            isinstance(attribute, Attribute)
            and isinstance(attribute.name, str)
            and bool(attribute.name.strip())
            for attribute in weights
        )
        and _has_valid_weights(weights)
        and not any(
            existing.id != rule_id
            for existing in repository.find_rules_by_name(name.strip())
        )
        and (
            not assigned_categories
            or all(
                assigned_categories.issubset({cat.name for cat in attribute.categories})
                for attribute in weights
            )
        )
    )

# Refactor
def _has_valid_weights(weights: Mapping[object, object]) -> bool:
    has_positive = False
    for weight in weights.values():
        if not isinstance(weight, (int, float, Decimal)) or isinstance(weight, bool):
            return False
        is_finite = (
            weight.is_finite() if isinstance(weight, Decimal)
            else isfinite(weight)
        )
        if not is_finite or weight < 0:
            return False
        if weight > 0:
            has_positive = True
    return has_positive

def _can_get_rule_by_name(repository: RuleRepository, name: object) -> bool:
    """Comprueba que el nombre sea una cadena no vacía con una única coincidencia."""
    if not isinstance(name, str) or not name.strip():
        return False
    return len(repository.find_rules_by_name(name.strip())) == 1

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
        _can_create_rule(self._repository, name, weights)
    )
    # ENSURE: regla creada con los datos pedidos, almacenada e identificador válido.
    @ensure(
        lambda self, name, weights, result:
        isinstance(result, Rule)
        and isinstance(result.id, UUID)
        and result.name == name.strip()
        and result.weights == dict(weights)
        and result.verify_integrity()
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
    @ensure(lambda result, rule_id:
            isinstance(result, Rule)
            and result.id == rule_id
            and result.verify_integrity()
            )
    def get_rule(self, rule_id: UUID) -> Rule | None:

        return self._repository.get_rule_by_id(rule_id)

    # REQUIRE: nombre válido y correspondiente exactamente a una regla existente.
    @require(lambda self, name: _can_get_rule_by_name(self._repository, name))
    # ENSURE: la regla devuelta tiene el nombre solicitado.
    @ensure(lambda result, name: isinstance(result, Rule) and result.name == name.strip() and result.verify_integrity())
    def get_rule_by_name(self, name: str) -> Rule:

        rules = self._repository.find_rules_by_name(name.strip())
        return rules[0]
    
    # No necesita REQUIRE porque no recibe parámetros ni necesita condiciones previas para consultar las reglas.
    # ENSURE: se devuelve una lista que contiene únicamente reglas.
    @ensure(
        lambda result:
        isinstance(result, list)
        and all(isinstance(rule, Rule) and rule.verify_integrity() for rule in result)
    )
    def get_all_rules(self) -> list[Rule]:

        return self._repository.get_all_rules()

    # ========================================================
    # UPDATE
    # ========================================================

    # REQUIRE: la regla debe existir, el nuevo nombre y los pesos deben ser válidos,
    # el nombre no puede pertenecer a otra regla y todos los atributos deben ser
    # compatibles con las categorías a las que ya está asignada la regla.
    @require(
        lambda self, rule_id, name, weights:
        _can_update_rule(self._repository, rule_id, name, weights)
    )
    # ENSURE: se devuelve la misma regla (mismo ID), con los cambios guardados sin duplicar nombres.
    @ensure(
        lambda self, rule_id, name, weights, result:
        isinstance(result, Rule)
        and result.id == rule_id
        and result.name == name.strip()
        and result.weights == dict(weights)
        and result.verify_integrity()
        and self._repository.get_rule_by_id(rule_id) == result
        and len(self._repository.find_rules_by_name(name.strip())) == 1
    )
    def update_rule(
        self,
        rule_id: UUID,
        name: str,
        weights: Mapping[Attribute, float]
    ) -> Rule:
        """Actualiza una regla existente validada y guarda los cambios en el repositorio."""
        updated_rule = Rule(id=rule_id, name=name.strip(), weights=dict(weights))
        return self._repository.update_rule(updated_rule)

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

    # REQUIRE: la categoría y la regla deben ser válidas, la regla debe existir
    # y todos los atributos de la regla deben pertenecer a esa categoría.
    # Si la categoría ya tenía una regla asignada, se sustituye por la nueva.
    @require(
        lambda self, category, rule_id:
        _can_assign_rule(self._repository, category, rule_id)
    )
    # ENSURE: la categoría queda asignada a la regla indicada.
    @ensure(
        lambda self, category, rule_id:
        self._repository.get_assigned_rule_id(category) == rule_id
        and self._repository.is_rule_assigned(rule_id)
        and category.name in self._repository.get_assigned_category_names(rule_id)
    )
    def assign_rule_to_category(self, category: Category, rule_id: UUID) -> None:
        self._repository.assign_rule_to_category(category, rule_id)

    # ========================================================
    # DESASIGNACIÓN
    # ========================================================

    # REQUIRE: la categoría debe ser válida y tener actualmente una regla asignada.
    @require(
        lambda self, category:
        _can_unassign_rule(self._repository, category)
    )
    # ENSURE: devuelve True y la categoría queda sin ninguna regla asignada.
    @ensure(
        lambda self, category, result:
        result is True
        and self._repository.get_assigned_rule_id(category) is None
    )
    def unassign_rule_from_category(self, category: Category) -> bool:
        return self._repository.unassign_rule_from_category(category)