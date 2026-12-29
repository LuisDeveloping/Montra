"""Integración por router: cuentas, categorías, movimientos, ahorros, resumen y transferencias entre cuentas."""

from datetime import timedelta

from app.dates import today_cr

from .conftest import Api


def code(response) -> str:  # type: ignore[no-untyped-def]
    return response.json()["error"]["code"]


def make_account(api: Api, bank: str, initial: str = "0.00") -> dict:
    r = api.post("/accounts", {"bank": bank, "name": f"Cuenta {bank}", "initial_balance": initial})
    assert r.status_code == 201, r.text
    return r.json()


def income(api: Api, account_id: str, amount: str, cats: dict[str, int]) -> dict:
    r = api.post(
        "/movements", {"account_id": account_id, "kind": "income", "amount": amount, "category_id": cats["Salario"]}
    )
    assert r.status_code == 201, r.text
    return r.json()


# --- Categorías -------------------------------------------------------------------
def test_categories_fixed_list(api: Api) -> None:
    r = api.get("/categories")
    assert r.status_code == 200
    assert len(r.json()) == 16
    assert [c["name"] for c in api.get("/categories", params={"kind": "income"}).json()] == [
        "Salario",
        "Trabajo independiente",
        "Intereses",
        "Regalos",
        "Otros ingresos",
    ]


# --- Cuentas ---------------------------------------------------------------------
def test_accounts_crud_and_rules(api: Api, category_ids: dict[str, int]) -> None:
    bn = make_account(api, "BN")
    assert bn["balance"] == "0.00" and bn["initial_balance"] == "0.00"
    assert code(api.post("/accounts", {"bank": "BN", "name": "Otra"})) == "duplicate_bank"
    assert api.post("/accounts", {"bank": "BCR", "name": "X"}).status_code == 422
    assert api.post("/accounts", {"bank": "BAC", "name": "X", "initial_balance": 5}).status_code == 422

    r = api.patch(f"/accounts/{bn['id']}", {"name": "Principal", "initial_balance": "30000.00"})
    assert r.status_code == 200 and r.json()["balance"] == "30000.00"

    api.post(
        "/movements",
        {"account_id": bn["id"], "kind": "expense", "amount": "20000.00", "category_id": category_ids["Salud"]},
    )
    assert code(api.patch(f"/accounts/{bn['id']}", {"initial_balance": "19999.99"})) == "negative_balance"
    assert code(api.delete(f"/accounts/{bn['id']}")) == "account_has_movements"

    bac = make_account(api, "BAC")
    assert api.post("/goals", {"name": "Marchamo"}).status_code == 201
    assert code(api.delete(f"/accounts/{bac['id']}")) == "account_has_savings"


def test_account_without_dependencies_can_be_deleted(api: Api) -> None:
    acc = make_account(api, "BAC")
    assert api.delete(f"/accounts/{acc['id']}").status_code == 204
    assert api.get(f"/accounts/{acc['id']}").status_code == 404


def test_data_isolation_between_users(api: Api, other_api: Api) -> None:
    acc = make_account(api, "BN")
    assert other_api.get(f"/accounts/{acc['id']}").status_code == 404
    assert other_api.get("/accounts").json() == []
    assert other_api.patch(f"/accounts/{acc['id']}", {"name": "Hack"}).status_code == 404


# --- Movimientos -----------------------------------------------------------------
def test_movements_rules(api: Api, category_ids: dict[str, int]) -> None:
    bn = make_account(api, "BN")
    exp = {"account_id": bn["id"], "kind": "expense", "amount": "1.00", "category_id": category_ids["Alimentación"]}
    assert code(api.post("/movements", exp)) == "insufficient_balance"

    inc = income(api, bn["id"], "60000.00", category_ids)
    assert inc["occurred_on"] == today_cr().isoformat()

    future = (today_cr() + timedelta(days=1)).isoformat()
    assert api.post("/movements", {**exp, "occurred_on": future}).status_code == 422
    wrong_cat = {**exp, "category_id": category_ids["Salario"]}
    assert api.post("/movements", wrong_cat).status_code == 422

    spent = api.post("/movements", {**exp, "amount": "50000.00", "description": "  "}).json()
    assert spent["description"] is None

    # Bajar el ingreso por debajo de lo gastado deja saldo negativo.
    assert code(api.patch(f"/movements/{inc['id']}", {"amount": "49999.99"})) == "negative_balance"
    assert code(api.delete(f"/movements/{inc['id']}")) == "negative_balance"
    # Subir el gasto más allá del saldo: sin fondos.
    assert code(api.patch(f"/movements/{spent['id']}", {"amount": "60000.01"})) == "insufficient_balance"

    r = api.patch(f"/movements/{spent['id']}", {"amount": "10000.00", "description": "Súper"})
    assert r.status_code == 200 and r.json()["description"] == "Súper"
    assert api.get(f"/accounts/{bn['id']}").json()["balance"] == "50000.00"
    assert api.delete(f"/movements/{spent['id']}").status_code == 204
    assert api.get(f"/accounts/{bn['id']}").json()["balance"] == "60000.00"


def test_history_filters(api: Api, category_ids: dict[str, int]) -> None:
    bn = make_account(api, "BN")
    bac = make_account(api, "BAC")
    income(api, bn["id"], "50000.00", category_ids)
    income(api, bac["id"], "90000.00", category_ids)
    api.post(
        "/movements",
        {
            "account_id": bn["id"],
            "kind": "expense",
            "amount": "2000.00",
            "category_id": category_ids["Alimentación"],
            "description": "Galletas de chocolate",
        },
    )
    env = api.post("/envelopes", {"name": "Gasolina"}).json()
    api.post(f"/envelopes/{env['id']}/deposit", {"amount": "10000.00"})

    all_items = api.get("/movements").json()
    assert all_items["total"] == 4
    assert {i["type"] for i in all_items["items"]} == {"income", "expense", "transfer"}
    transfer = next(i for i in all_items["items"] if i["type"] == "transfer")
    assert transfer["transfer"]["target"] == {"kind": "envelope", "id": env["id"], "name": "Gasolina"}
    assert transfer["account"]["bank"] == "BN" and transfer["category"] is None

    assert api.get("/movements", params={"type": "income"}).json()["total"] == 2
    assert api.get("/movements", params={"type": "expense"}).json()["total"] == 1
    assert api.get("/movements", params={"bank": "BAC"}).json()["total"] == 1
    assert api.get("/movements", params={"q": "GALLETAS"}).json()["total"] == 1
    assert api.get("/movements", params={"q": "salario"}).json()["total"] == 2
    assert api.get("/movements", params={"q": "Gasolina"}).json()["total"] == 0  # q no alcanza transferencias
    page = api.get("/movements", params={"limit": 1, "offset": 1}).json()
    assert len(page["items"]) == 1 and page["limit"] == 1 and page["offset"] == 1
    assert api.get("/movements", params={"limit": 101}).status_code == 422
    assert api.get("/movements", params={"bank": "BCR"}).status_code == 422


# --- Ahorros BN -----------------------------------------------------------------------
def test_envelopes_flow(api: Api, category_ids: dict[str, int]) -> None:
    assert code(api.post("/envelopes", {"name": "Gasolina"})) == "bank_account_missing"
    bn = make_account(api, "BN", "25000.00")
    env = api.post("/envelopes", {"name": "Gasolina"}).json()
    assert env["balance"] == "0.00"
    assert code(api.post("/envelopes", {"name": "gasolina"})) == "duplicate_name"

    assert code(api.post(f"/envelopes/{env['id']}/deposit", {"amount": "25000.01"})) == "insufficient_balance"
    dep = api.post(f"/envelopes/{env['id']}/deposit", {"amount": "10000.00"})
    assert dep.status_code == 201 and dep.json()["direction"] == "to_savings"
    assert code(api.post(f"/envelopes/{env['id']}/withdraw", {"amount": "10000.01"})) == "insufficient_balance"
    api.post(f"/envelopes/{env['id']}/withdraw", {"amount": "4000.00"})

    bn_view = api.get("/savings/bn").json()
    assert bn_view["account"]["balance"] == "19000.00"
    assert bn_view["envelopes"] == [{"id": env["id"], "name": "Gasolina", "balance": "6000.00"}]
    assert bn_view["total"] == "25000.00"

    assert code(api.delete(f"/envelopes/{env['id']}")) == "envelope_not_empty"
    # Gastar la cuenta principal impide deshacer el retiro del sobre.
    api.post(
        "/movements",
        {"account_id": bn["id"], "kind": "expense", "amount": "19000.00", "category_id": category_ids["Salud"]},
    )
    withdraw = next(i for i in api.get("/movements").json()["items"] if i["transfer"] and i["transfer"]["direction"] == "from_savings")
    assert code(api.delete(f"/transfers/{withdraw['id']}")) == "negative_balance"

    api.post(f"/envelopes/{env['id']}/withdraw", {"amount": "6000.00"})
    assert api.patch(f"/envelopes/{env['id']}", {"name": "Combustible"}).json()["name"] == "Combustible"
    assert api.delete(f"/envelopes/{env['id']}").status_code == 204
    assert api.get("/savings/bn").json()["envelopes"] == []
    assert api.post("/envelopes", {"name": "Combustible"}).status_code == 201  # el nombre vuelve a estar libre
    assert len([i for i in api.get("/movements").json()["items"] if i["type"] == "transfer"]) == 3  # historial


# --- Ahorros BAC ------------------------------------------------------------------------
def test_goals_flow(api: Api) -> None:
    assert api.get("/savings/bac").json() == {"account": None, "goals": {"active": [], "closed": []}, "total": "0.00"}
    make_account(api, "BAC", "90000.00")
    goal = api.post("/goals", {"name": "Marchamo", "target_date": "2027-11-30"}).json()
    assert goal["status"] == "active" and goal["balance"] == "0.00"

    assert code(api.post(f"/goals/{goal['id']}/withdraw-all")) == "goal_empty"
    assert code(api.post(f"/goals/{goal['id']}/deposit", {"amount": "90000.01"})) == "insufficient_balance"
    api.post(f"/goals/{goal['id']}/deposit", {"amount": "15000.00"})
    assert code(api.delete(f"/goals/{goal['id']}")) == "goal_not_empty"

    bac = api.get("/savings/bac").json()
    assert bac["account"]["balance"] == "75000.00" and bac["total"] == "90000.00"
    assert api.get("/summary").json()["total_balance"] == "75000.00"  # sin objetivos (RN-06)

    patched = api.patch(f"/goals/{goal['id']}", {"target_date": None}).json()
    assert patched["target_date"] is None and patched["name"] == "Marchamo"

    closing = api.post(f"/goals/{goal['id']}/withdraw-all", {})
    assert closing.status_code == 201
    assert closing.json()["closes_goal"] is True and closing.json()["amount"] == "15000.00"

    bac = api.get("/savings/bac").json()
    assert bac["goals"]["active"] == [] and bac["goals"]["closed"][0]["status"] == "closed"
    assert bac["account"]["balance"] == "90000.00"

    assert code(api.post(f"/goals/{goal['id']}/deposit", {"amount": "1.00"})) == "goal_closed"
    assert code(api.patch(f"/goals/{goal['id']}", {"name": "Otro"})) == "goal_closed"
    assert code(api.delete(f"/goals/{goal['id']}")) == "goal_closed"
    assert code(api.delete(f"/transfers/{closing.json()['id']}")) == "closing_transfer_locked"


# --- Resumen ------------------------------------------------------------------------------
def test_summary(api: Api, category_ids: dict[str, int]) -> None:
    empty = api.get("/summary").json()
    assert empty["total_balance"] == "0.00" and empty["accounts_count"] == 0
    bn = make_account(api, "BN")
    bac = make_account(api, "BAC")
    income(api, bac["id"], "120000.00", category_ids)
    income(api, bn["id"], "30000.00", category_ids)
    api.post(
        "/movements",
        {"account_id": bn["id"], "kind": "expense", "amount": "2000.00", "category_id": category_ids["Alimentación"]},
    )
    env = api.post("/envelopes", {"name": "Gasolina"}).json()
    api.post(f"/envelopes/{env['id']}/deposit", {"amount": "10000.00"})
    goal = api.post("/goals", {"name": "Marchamo"}).json()
    api.post(f"/goals/{goal['id']}/deposit", {"amount": "20000.00"})

    s = api.get("/summary").json()
    assert s["accounts_count"] == 2
    # BN 18 000 + sobre 10 000 + BAC 100 000 (sin el objetivo de 20 000)
    assert s["total_balance"] == "128000.00"
    assert s["month"]["income"] == "150000.00"
    assert s["month"]["expense"] == "2000.00"
    assert s["month"]["available_to_save"] == "148000.00"

    accounts = {a["bank"]: a for a in api.get("/accounts").json()}
    assert accounts["BN"]["month_income"] == "30000.00" and accounts["BN"]["month_expense"] == "2000.00"


# --- v1.1: transferencias entre cuentas -------------------------------------------------
def test_account_transfers_flow(api: Api, other_api: Api, category_ids: dict[str, int]) -> None:
    bn = make_account(api, "BN")
    bac = make_account(api, "BAC")
    income(api, bac["id"], "100000.00", category_ids)
    summary_before = api.get("/summary").json()

    def transfer(src: str, dst: str, amount: str, **extra: str):  # type: ignore[no-untyped-def]
        return api.post("/account-transfers", {"from_account_id": src, "to_account_id": dst, "amount": amount, **extra})

    # RN-62: no más de lo que tiene el origen; RN-61: cuentas distintas.
    assert code(transfer(bac["id"], bn["id"], "100000.01")) == "insufficient_balance"
    r = transfer(bac["id"], bac["id"], "10.00")
    assert r.status_code == 422 and r.json()["error"]["details"][0]["field"] == "to_account_id"

    r = transfer(bac["id"], bn["id"], "60000.00", description="Para el marchamo")
    assert r.status_code == 201, r.text
    at = r.json()
    assert at["amount"] == "60000.00" and at["occurred_on"] == today_cr().isoformat()
    assert transfer(bn["id"], bac["id"], "10000.00").status_code == 201

    # Saldos: BAC 100 000 − 60 000 + 10 000; BN 60 000 − 10 000.
    accounts = {a["bank"]: a for a in api.get("/accounts").json()}
    assert accounts["BAC"]["balance"] == "50000.00" and accounts["BN"]["balance"] == "50000.00"
    # RN-60: no cuenta en Entradas y Salidas ni en las métricas; el saldo total no cambia.
    assert accounts["BN"]["month_income"] == "0.00" and accounts["BAC"]["month_expense"] == "0.00"
    summary_after = api.get("/summary").json()
    assert summary_after["total_balance"] == summary_before["total_balance"]
    assert summary_after["month"] == summary_before["month"]

    # RF-62: historial solo en "Todos"; bank por origen o destino; q por descripción.
    items = api.get("/movements").json()["items"]
    item = next(i for i in items if i["id"] == at["id"])
    assert item["type"] == "account_transfer" and item["category"] is None and item["transfer"] is None
    assert item["account"]["bank"] == "BAC"
    assert item["account_transfer"]["from_account"]["id"] == bac["id"]
    assert item["account_transfer"]["to_account"]["id"] == bn["id"]
    assert next(i for i in items if i["type"] == "income")["account_transfer"] is None
    assert api.get("/movements", params={"type": "income"}).json()["total"] == 1
    assert api.get("/movements", params={"type": "expense"}).json()["total"] == 0
    assert api.get("/movements", params={"bank": "BN"}).json()["total"] == 2
    assert api.get("/movements", params={"q": "marchamo"}).json()["total"] == 1

    # Aislamiento y RN-43: otra persona no ve ni borra; la cuenta con transferencias no se elimina.
    assert other_api.delete(f"/account-transfers/{at['id']}").status_code == 404
    assert code(api.delete(f"/accounts/{bn['id']}")) == "account_has_transfers"

    # RN-63: eliminar se bloquea si el destino quedaría negativo.
    api.post(
        "/movements",
        {"account_id": bn["id"], "kind": "expense", "amount": "45000.00", "category_id": category_ids["Salud"]},
    )
    assert code(api.delete(f"/account-transfers/{at['id']}")) == "negative_balance"
    income(api, bn["id"], "60000.00", category_ids)
    assert api.delete(f"/account-transfers/{at['id']}").status_code == 204
    assert api.delete(f"/account-transfers/{at['id']}").status_code == 404
    accounts = {a["bank"]: a for a in api.get("/accounts").json()}
    assert accounts["BAC"]["balance"] == "110000.00" and accounts["BN"]["balance"] == "5000.00"


def test_account_transfer_to_unknown_account_is_404(api: Api, other_api: Api) -> None:
    bn = make_account(api, "BN")
    foreign = make_account(other_api, "BAC")
    r = api.post("/account-transfers", {"from_account_id": bn["id"], "to_account_id": foreign["id"], "amount": "1.00"})
    assert r.status_code == 404
