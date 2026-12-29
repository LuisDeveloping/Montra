"""T-04: reglas de bloqueo (RN-21, RN-22, RN-33, RN-35, RN-42, RN-43, RN-47, RF-49, RN-62, RN-63)."""

from decimal import Decimal as D
from uuid import uuid4

import pytest

from app.domain import rules
from app.domain.rules import MovementState
from app.errors import BusinessRuleError
from app.models import GoalStatus
from app.models import MovementKind as K
from app.models import TransferDirection as T


def code_of(fn, *args, **kwargs) -> str:  # type: ignore[no-untyped-def]
    with pytest.raises(BusinessRuleError) as info:
        fn(*args, **kwargs)
    return info.value.code


# --- RN-21 / RN-33: fondos suficientes ---------------------------------------------
def test_ensure_sufficient_allows_exact_amount() -> None:
    rules.ensure_sufficient(D("1000"), D("1000"))


def test_ensure_sufficient_blocks_more_than_available() -> None:
    assert code_of(rules.ensure_sufficient, D("999.99"), D("1000")) == "insufficient_balance"


# --- RN-42: movimientos nuevos --------------------------------------------------------
def test_expense_cannot_leave_account_negative() -> None:
    assert code_of(rules.check_new_movement, D("500"), K.EXPENSE, D("501")) == "insufficient_balance"
    rules.check_new_movement(D("500"), K.EXPENSE, D("500"))


def test_income_is_always_allowed() -> None:
    rules.check_new_movement(D("0"), K.INCOME, D("1000000"))


# --- RN-42: eliminar movimientos -------------------------------------------------------
def test_deleting_income_blocked_if_balance_goes_negative() -> None:
    m = MovementState(uuid4(), K.INCOME, D("60000"))
    assert code_of(rules.check_movement_delete, D("50000"), m) == "negative_balance"
    rules.check_movement_delete(D("60000"), m)


def test_deleting_expense_always_allowed() -> None:
    rules.check_movement_delete(D("0"), MovementState(uuid4(), K.EXPENSE, D("10")))


# --- RF-26 / RN-42: editar movimientos --------------------------------------------------
def test_update_amount_of_expense_within_same_account() -> None:
    acc = uuid4()
    old = MovementState(acc, K.EXPENSE, D("2000"))
    # Saldo actual 1 000 (ya descontado el gasto de 2 000): puede subir hasta 3 000.
    rules.check_movement_update({acc: D("1000")}, old, MovementState(acc, K.EXPENSE, D("3000")))
    assert (
        code_of(rules.check_movement_update, {acc: D("1000")}, old, MovementState(acc, K.EXPENSE, D("3000.01")))
        == "insufficient_balance"
    )


def test_update_income_to_expense_doubles_the_impact() -> None:
    acc = uuid4()
    old = MovementState(acc, K.INCOME, D("1000"))
    # Saldo 1 500: quitar el ingreso (−1 000) y aplicar gasto (−1 000) deja −500.
    assert (
        code_of(rules.check_movement_update, {acc: D("1500")}, old, MovementState(acc, K.EXPENSE, D("1000")))
        == "insufficient_balance"
    )


def test_update_lowering_income_blocked_with_negative_balance() -> None:
    acc = uuid4()
    old = MovementState(acc, K.INCOME, D("5000"))
    assert (
        code_of(rules.check_movement_update, {acc: D("1000")}, old, MovementState(acc, K.INCOME, D("3999")))
        == "negative_balance"
    )


def test_update_moving_income_to_other_account_checks_old_account() -> None:
    a, b = uuid4(), uuid4()
    old = MovementState(a, K.INCOME, D("5000"))
    new = MovementState(b, K.INCOME, D("5000"))
    assert code_of(rules.check_movement_update, {a: D("4000"), b: D("0")}, old, new) == "negative_balance"
    rules.check_movement_update({a: D("5000"), b: D("0")}, old, new)


def test_update_moving_expense_to_other_account_checks_new_account() -> None:
    a, b = uuid4(), uuid4()
    old = MovementState(a, K.EXPENSE, D("5000"))
    new = MovementState(b, K.EXPENSE, D("5000"))
    assert code_of(rules.check_movement_update, {a: D("0"), b: D("4999")}, old, new) == "insufficient_balance"


def test_update_deltas_same_account_net_out() -> None:
    acc = uuid4()
    deltas = rules.movement_update_deltas(
        MovementState(acc, K.EXPENSE, D("2000")), MovementState(acc, K.EXPENSE, D("2500"))
    )
    assert deltas == {acc: D("-500")}


# --- RF-33: saldo inicial ----------------------------------------------------------------
def test_initial_balance_change_blocked_if_negative() -> None:
    # Saldo 5 000 con inicial 10 000: bajar el inicial a 4 999 deja −1.
    assert code_of(rules.check_initial_balance_change, D("5000"), D("10000"), D("4999")) == "negative_balance"
    rules.check_initial_balance_change(D("5000"), D("10000"), D("5000"))


# --- RN-43 / RN-47: eliminar cuentas -------------------------------------------------------
def test_account_delete_rules() -> None:
    assert code_of(rules.check_account_delete, True, False) == "account_has_movements"
    assert code_of(rules.check_account_delete, False, True) == "account_has_savings"
    assert code_of(rules.check_account_delete, True, True) == "account_has_movements"
    assert code_of(rules.check_account_delete, False, True, True) == "account_has_transfers"
    rules.check_account_delete(False, False, False)
    rules.check_account_delete(False, False)


# --- RN-22: sobres ---------------------------------------------------------------------------
def test_envelope_delete_requires_zero_balance() -> None:
    assert code_of(rules.check_envelope_delete, D("0.01")) == "envelope_not_empty"
    rules.check_envelope_delete(D("0.00"))


# --- RN-32, RN-35, RF-48, RF-49: objetivos ------------------------------------------------------
def test_closed_goal_receives_nothing() -> None:
    assert code_of(rules.check_goal_open, GoalStatus.CLOSED) == "goal_closed"
    rules.check_goal_open(GoalStatus.ACTIVE)


def test_goal_delete_rules() -> None:
    assert code_of(rules.check_goal_delete, GoalStatus.CLOSED, D("0")) == "goal_closed"
    assert code_of(rules.check_goal_delete, GoalStatus.ACTIVE, D("1")) == "goal_not_empty"
    rules.check_goal_delete(GoalStatus.ACTIVE, D("0"))


def test_goal_withdraw_all_rules() -> None:
    assert code_of(rules.check_goal_withdraw_all, GoalStatus.CLOSED, D("100")) == "goal_closed"
    assert code_of(rules.check_goal_withdraw_all, GoalStatus.ACTIVE, D("0")) == "goal_empty"
    rules.check_goal_withdraw_all(GoalStatus.ACTIVE, D("0.01"))


# --- RF-27, RN-35, RN-42: eliminar transferencias ---------------------------------------------------
def _delete(**overrides):  # type: ignore[no-untyped-def]
    params = {
        "direction": T.TO_SAVINGS,
        "amount": D("10000"),
        "closes_goal": False,
        "savings_deleted": False,
        "account_balance": D("0"),
        "savings_balance": D("10000"),
    }
    params.update(overrides)
    return rules.check_transfer_delete(**params)


def test_deleting_deposit_returns_money_to_account() -> None:
    _delete()


def test_deleting_deposit_blocked_if_savings_already_spent() -> None:
    assert code_of(_delete, savings_balance=D("9999")) == "negative_balance"


def test_deleting_withdrawal_blocked_if_account_cannot_cover_it() -> None:
    assert (
        code_of(_delete, direction=T.FROM_SAVINGS, account_balance=D("9999"), savings_balance=D("0"))
        == "negative_balance"
    )
    _delete(direction=T.FROM_SAVINGS, account_balance=D("10000"), savings_balance=D("0"))


def test_closing_withdrawal_is_locked() -> None:
    assert (
        code_of(_delete, direction=T.FROM_SAVINGS, closes_goal=True, account_balance=D("1000000"))
        == "closing_transfer_locked"
    )


def test_withdrawal_of_deleted_envelope_cannot_be_undone() -> None:
    assert (
        code_of(
            _delete,
            direction=T.FROM_SAVINGS,
            savings_deleted=True,
            account_balance=D("10000"),
            savings_balance=D("0"),
        )
        == "savings_deleted"
    )


# --- v1.1: transferencias entre cuentas (RN-62, RN-63) ----------------------------------
def test_account_transfer_requires_funds_in_origin() -> None:
    rules.check_new_account_transfer(D("50000"), D("50000"))
    assert code_of(rules.check_new_account_transfer, D("49999.99"), D("50000")) == "insufficient_balance"


def test_deleting_account_transfer_blocked_if_destination_goes_negative() -> None:
    rules.check_account_transfer_delete(D("50000"), D("50000"))
    assert code_of(rules.check_account_transfer_delete, D("49999.99"), D("50000")) == "negative_balance"
