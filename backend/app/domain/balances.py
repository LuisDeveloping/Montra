"""Cálculo de saldos (RN-01 a RN-07, RN-13). Funciones puras con Decimal.

Las vistas de la base de datos (v_account_balances, v_envelope_balances y
v_goal_balances) aplican exactamente estas fórmulas; estas funciones son la
referencia probada y se usan para proyectar saldos antes de cada operación.
"""

from collections.abc import Iterable
from decimal import Decimal

from app.models import MovementKind, TransferDirection

ZERO = Decimal("0.00")


def movement_effect(kind: MovementKind, amount: Decimal) -> Decimal:
    """Efecto de un movimiento sobre el saldo de su cuenta principal."""
    return amount if kind == MovementKind.INCOME else -amount


def transfer_account_effect(direction: TransferDirection, amount: Decimal) -> Decimal:
    """Efecto de una transferencia interna sobre la cuenta principal."""
    return -amount if direction == TransferDirection.TO_SAVINGS else amount


def transfer_savings_effect(direction: TransferDirection, amount: Decimal) -> Decimal:
    """Efecto de una transferencia interna sobre el sobre u objetivo."""
    return -transfer_account_effect(direction, amount)


def account_balance(
    initial_balance: Decimal,
    movements: Iterable[tuple[MovementKind, Decimal]],
    transfers: Iterable[tuple[TransferDirection, Decimal]],
    account_transfers_in: Iterable[Decimal] = (),
    account_transfers_out: Iterable[Decimal] = (),
) -> Decimal:
    """RN-02: saldo inicial + ingresos − gastos − enviado a ahorros + vuelto de ahorros
    + recibido de la otra cuenta − enviado a la otra cuenta (v1.1)."""
    total = initial_balance
    total += sum((movement_effect(k, a) for k, a in movements), ZERO)
    total += sum((transfer_account_effect(d, a) for d, a in transfers), ZERO)
    total += sum(account_transfers_in, ZERO)
    total -= sum(account_transfers_out, ZERO)
    return total


def savings_balance(transfers: Iterable[tuple[TransferDirection, Decimal]]) -> Decimal:
    """RN-03: dinero recibido − dinero retirado. Nace en ₡0."""
    return sum((transfer_savings_effect(d, a) for d, a in transfers), ZERO)


def bank_total(account: Decimal, active_savings: Iterable[Decimal]) -> Decimal:
    """RN-04 y RN-05: cuenta principal + sobres u objetivos activos."""
    return account + sum(active_savings, ZERO)


def summary_total(accounts: Iterable[Decimal], active_envelopes: Iterable[Decimal]) -> Decimal:
    """RN-06: cuentas principales + sobres del BN. Sin objetivos del BAC."""
    return sum(accounts, ZERO) + sum(active_envelopes, ZERO)


def available_to_save(month_income: Decimal, month_expense: Decimal) -> Decimal:
    """RN-13: ingresos del mes − gastos del mes."""
    return month_income - month_expense
