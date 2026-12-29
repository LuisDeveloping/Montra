"""T-04: cálculo de saldos (RN-02 a RN-06, RN-13)."""

from decimal import Decimal as D

from app.domain.balances import (
    account_balance,
    available_to_save,
    bank_total,
    movement_effect,
    savings_balance,
    summary_total,
    transfer_account_effect,
    transfer_savings_effect,
)
from app.models import MovementKind as K
from app.models import TransferDirection as T


def test_movement_effect_sign_comes_from_kind() -> None:
    assert movement_effect(K.INCOME, D("100.00")) == D("100.00")
    assert movement_effect(K.EXPENSE, D("100.00")) == D("-100.00")


def test_transfer_effects_are_mirrored() -> None:
    assert transfer_account_effect(T.TO_SAVINGS, D("50")) == D("-50")
    assert transfer_savings_effect(T.TO_SAVINGS, D("50")) == D("50")
    assert transfer_account_effect(T.FROM_SAVINGS, D("50")) == D("50")
    assert transfer_savings_effect(T.FROM_SAVINGS, D("50")) == D("-50")


def test_account_starts_at_initial_balance() -> None:
    assert account_balance(D("0.00"), [], []) == D("0.00")
    assert account_balance(D("30000.00"), [], []) == D("30000.00")


def test_account_balance_rn02() -> None:
    # 30 000 inicial + 60 000 ingreso − 2 000 gasto − 10 000 al sobre + 3 000 de vuelta
    balance = account_balance(
        D("30000.00"),
        [(K.INCOME, D("60000.00")), (K.EXPENSE, D("2000.00"))],
        [(T.TO_SAVINGS, D("10000.00")), (T.FROM_SAVINGS, D("3000.00"))],
    )
    assert balance == D("81000.00")


def test_account_balance_with_account_transfers_v11() -> None:
    # 81 000 del caso anterior + 5 000 recibidos de la otra cuenta − 20 000 enviados
    balance = account_balance(
        D("30000.00"),
        [(K.INCOME, D("60000.00")), (K.EXPENSE, D("2000.00"))],
        [(T.TO_SAVINGS, D("10000.00")), (T.FROM_SAVINGS, D("3000.00"))],
        account_transfers_in=[D("5000.00")],
        account_transfers_out=[D("20000.00")],
    )
    assert balance == D("66000.00")


def test_savings_balance_rn03() -> None:
    assert savings_balance([]) == D("0.00")
    assert savings_balance([(T.TO_SAVINGS, D("10000")), (T.TO_SAVINGS, D("5000")), (T.FROM_SAVINGS, D("2500"))]) == D(
        "12500"
    )


def test_bn_total_examples_rn04() -> None:
    assert bank_total(D("25000"), [D("10000"), D("10000")]) == D("45000")
    assert bank_total(D("35000"), [D("20000"), D("10000")]) == D("65000")


def test_bac_total_rn05() -> None:
    assert bank_total(D("90000"), [D("15000")]) == D("105000")


def test_summary_total_excludes_goals_rn06() -> None:
    # Cuentas BN 25 000 y BAC 90 000; sobre 10 000. El objetivo del BAC no entra.
    assert summary_total([D("25000"), D("90000")], [D("10000")]) == D("125000")


def test_available_to_save_rn13() -> None:
    assert available_to_save(D("120000.00"), D("2000.00")) == D("118000.00")
    assert available_to_save(D("0"), D("5000")) == D("-5000")


def test_decimal_precision_is_exact() -> None:
    balance = account_balance(D("0.10"), [(K.INCOME, D("0.20"))], [])
    assert balance == D("0.30")
