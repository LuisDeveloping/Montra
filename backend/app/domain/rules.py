"""Reglas de bloqueo (RN-21, RN-22, RN-31 a RN-35, RN-42, RN-43, RN-47, RF-49, RN-62, RN-63).

Funciones puras: reciben saldos actuales y la operación, y lanzan
BusinessRuleError si la operación no se permite.
"""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domain.balances import ZERO, movement_effect, transfer_account_effect, transfer_savings_effect
from app.errors import BusinessRuleError
from app.models import GoalStatus, MovementKind, TransferDirection


@dataclass(frozen=True)
class MovementState:
    account_id: UUID
    kind: MovementKind
    amount: Decimal


def ensure_sufficient(available: Decimal, amount: Decimal) -> None:
    """RN-21, RN-33: no se mueve más dinero del que tiene el origen."""
    if amount > available:
        raise BusinessRuleError("insufficient_balance")


def check_new_movement(account_balance: Decimal, kind: MovementKind, amount: Decimal) -> None:
    """Un gasto no puede dejar la cuenta en negativo (RN-42)."""
    if kind == MovementKind.EXPENSE:
        ensure_sufficient(account_balance, amount)


def check_movement_delete(account_balance: Decimal, movement: MovementState) -> None:
    """Eliminar un ingreso resta su monto; no puede dejar la cuenta en negativo (RN-42)."""
    if account_balance - movement_effect(movement.kind, movement.amount) < ZERO:
        raise BusinessRuleError("negative_balance")


def movement_update_deltas(old: MovementState, new: MovementState) -> dict[UUID, Decimal]:
    """Cambio de saldo por cuenta al reemplazar `old` por `new`."""
    deltas: dict[UUID, Decimal] = {}
    deltas[old.account_id] = deltas.get(old.account_id, ZERO) - movement_effect(old.kind, old.amount)
    deltas[new.account_id] = deltas.get(new.account_id, ZERO) + movement_effect(new.kind, new.amount)
    return deltas


def check_movement_update(balances: dict[UUID, Decimal], old: MovementState, new: MovementState) -> None:
    """RF-26, RN-42: editar se bloquea si algún saldo queda negativo.

    Si la cuenta que queda negativa es la del movimiento editado y este es un
    gasto, el gasto no tiene fondos (insufficient_balance); en otro caso la
    edición deja un saldo negativo (negative_balance).
    """
    for account_id, delta in movement_update_deltas(old, new).items():
        if balances[account_id] + delta < ZERO:
            if account_id == new.account_id and new.kind == MovementKind.EXPENSE:
                raise BusinessRuleError("insufficient_balance")
            raise BusinessRuleError("negative_balance")


def check_initial_balance_change(current_balance: Decimal, old_initial: Decimal, new_initial: Decimal) -> None:
    """RF-33: el saldo inicial cambia solo si ningún saldo queda negativo."""
    if current_balance - old_initial + new_initial < ZERO:
        raise BusinessRuleError("negative_balance")


def check_account_delete(has_movements: bool, has_savings: bool, has_account_transfers: bool = False) -> None:
    """RN-43 (incluye transferencias entre cuentas, v1.1) y RN-47."""
    if has_movements:
        raise BusinessRuleError("account_has_movements")
    if has_account_transfers:
        raise BusinessRuleError("account_has_transfers")
    if has_savings:
        raise BusinessRuleError("account_has_savings")


def check_envelope_delete(envelope_balance: Decimal) -> None:
    """RN-22: solo se elimina un sobre con saldo ₡0."""
    if envelope_balance != ZERO:
        raise BusinessRuleError("envelope_not_empty")


def check_goal_open(status: GoalStatus) -> None:
    """RN-32: un objetivo cerrado no recibe dinero ni se edita."""
    if status == GoalStatus.CLOSED:
        raise BusinessRuleError("goal_closed")


def check_goal_delete(status: GoalStatus, goal_balance: Decimal) -> None:
    """RF-48, RF-49: cerrados no se eliminan; activos solo con saldo ₡0."""
    check_goal_open(status)
    if goal_balance != ZERO:
        raise BusinessRuleError("goal_not_empty")


def check_goal_withdraw_all(status: GoalStatus, goal_balance: Decimal) -> None:
    """RN-35: retiro total solo con el objetivo activo y saldo mayor que ₡0."""
    check_goal_open(status)
    if goal_balance <= ZERO:
        raise BusinessRuleError("goal_empty")


def check_transfer_delete(
    *,
    direction: TransferDirection,
    amount: Decimal,
    closes_goal: bool,
    savings_deleted: bool,
    account_balance: Decimal,
    savings_balance: Decimal,
) -> None:
    """RF-27, RN-35, RN-42: eliminar una transferencia revierte su efecto en ambos lados."""
    if closes_goal:
        raise BusinessRuleError("closing_transfer_locked")
    if account_balance - transfer_account_effect(direction, amount) < ZERO:
        raise BusinessRuleError("negative_balance")
    if savings_balance - transfer_savings_effect(direction, amount) < ZERO:
        raise BusinessRuleError("negative_balance")
    # Un sobre u objetivo eliminado tiene saldo ₡0 y no puede volver a tener dinero.
    if savings_deleted:
        raise BusinessRuleError("savings_deleted")


def check_new_account_transfer(from_balance: Decimal, amount: Decimal) -> None:
    """RN-62: no se transfiere más de lo que tiene la cuenta de origen."""
    ensure_sufficient(from_balance, amount)


def check_account_transfer_delete(to_balance: Decimal, amount: Decimal) -> None:
    """RN-63: eliminar la transferencia devuelve el dinero al origen; el destino no puede quedar negativo."""
    if to_balance - amount < ZERO:
        raise BusinessRuleError("negative_balance")
