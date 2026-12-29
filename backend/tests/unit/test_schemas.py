"""Validaciones de entrada (RN-40, RN-41, RN-45, RN-48, RN-52 y convenciones del contrato)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.dates import today_cr
from app.schemas.account_transfers import AccountTransferCreate
from app.schemas.accounts import AccountCreate, AccountUpdate
from app.schemas.movements import MovementCreate, MovementUpdate
from app.schemas.savings import DepositIn, GoalUpdate

ACC = "8a0c2f3e-1d6b-4f53-9d3e-0c1b2a3d4e5f"


def movement(**overrides):  # type: ignore[no-untyped-def]
    data = {"account_id": ACC, "kind": "expense", "amount": "2000.00", "category_id": 7}
    data.update(overrides)
    return MovementCreate.model_validate(data)


def test_money_is_text_with_two_decimals() -> None:
    assert movement(amount="2000").amount == Decimal("2000.00")
    assert movement(amount="0.5").amount == Decimal("0.50")


@pytest.mark.parametrize("bad", [2000, 2000.0, "0", "0.00", "-5", "1,000", "1.234", "abc", "1234567890123.00"])
def test_invalid_amounts_rejected(bad: object) -> None:
    with pytest.raises(ValidationError):
        movement(amount=bad)


def test_max_amount_fits_numeric_14_2() -> None:
    assert movement(amount="999999999999.99").amount == Decimal("999999999999.99")


def test_future_date_rejected_rn41() -> None:
    with pytest.raises(ValidationError):
        movement(occurred_on=(today_cr() + timedelta(days=1)).isoformat())
    assert movement(occurred_on=today_cr().isoformat()).occurred_on == today_cr()


def test_description_trimmed_empty_is_null_max_120() -> None:
    assert movement(description="  ").description is None
    assert movement(description="  Galletas  ").description == "Galletas"
    assert movement(description="x" * 120).description == "x" * 120
    with pytest.raises(ValidationError):
        movement(description="x" * 121)


def test_unknown_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        movement(user_id=ACC)


def test_bcr_is_not_a_valid_bank_rn45() -> None:
    with pytest.raises(ValidationError):
        AccountCreate.model_validate({"bank": "BCR", "name": "Ahorro"})


def test_account_defaults_and_initial_balance_rules() -> None:
    account = AccountCreate.model_validate({"bank": "BN", "name": "  Cuenta  "})
    assert account.initial_balance == Decimal("0.00")
    assert account.name == "Cuenta"
    assert AccountCreate.model_validate({"bank": "BAC", "name": "P", "initial_balance": "0"}).initial_balance == 0
    with pytest.raises(ValidationError):
        AccountCreate.model_validate({"bank": "BN", "name": "P", "initial_balance": "-1.00"})
    with pytest.raises(ValidationError):
        AccountCreate.model_validate({"bank": "BN", "name": "   "})
    with pytest.raises(ValidationError):
        AccountCreate.model_validate({"bank": "BN", "name": "x" * 61})


def test_patch_rejects_null_for_required_fields() -> None:
    with pytest.raises(ValidationError):
        AccountUpdate.model_validate({"name": None})
    with pytest.raises(ValidationError):
        MovementUpdate.model_validate({"amount": None})
    update = MovementUpdate.model_validate({"description": None})
    assert "description" in update.model_fields_set and update.description is None


def test_goal_patch_null_clears_target_date() -> None:
    update = GoalUpdate.model_validate({"target_date": None})
    assert "target_date" in update.model_fields_set and update.target_date is None


def test_deposit_requires_positive_amount() -> None:
    with pytest.raises(ValidationError):
        DepositIn.model_validate({"amount": "0.00"})
    assert DepositIn.model_validate({"amount": "10000.00"}).occurred_on is None


ACC2 = "1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d"


def test_account_transfer_requires_distinct_accounts_rn61() -> None:
    with pytest.raises(ValidationError) as info:
        AccountTransferCreate.model_validate({"from_account_id": ACC, "to_account_id": ACC, "amount": "100.00"})
    assert info.value.errors()[0]["loc"] == ("to_account_id",)
    data = AccountTransferCreate.model_validate(
        {"from_account_id": ACC, "to_account_id": ACC2, "amount": "100.00", "description": "  "}
    )
    assert data.description is None and data.occurred_on is None


def test_account_transfer_amount_and_date_rules() -> None:
    base = {"from_account_id": ACC, "to_account_id": ACC2}
    with pytest.raises(ValidationError):
        AccountTransferCreate.model_validate({**base, "amount": "0.00"})
    with pytest.raises(ValidationError):
        AccountTransferCreate.model_validate({**base, "amount": 100})
    with pytest.raises(ValidationError):
        future = (today_cr() + timedelta(days=1)).isoformat()
        AccountTransferCreate.model_validate({**base, "amount": "100.00", "occurred_on": future})
