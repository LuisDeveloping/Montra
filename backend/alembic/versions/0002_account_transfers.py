"""v1.1: transferencias entre cuentas (D-44).

Agrega la tabla account_transfers (BN <-> BAC), su RLS y recrea
v_account_balances para que reste lo enviado y sume lo recibido.

Revision ID: 0002_account_transfers
Revises: 0001_initial_schema
Create Date: 2026-12-26
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_account_transfers"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


UPGRADE_SQL = r"""
-- ---------------------------------------------------------------------------
-- account_transfers: transferencias entre cuentas (no se editan, RF-63)
-- ---------------------------------------------------------------------------
create table public.account_transfers (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  from_account_id uuid not null references public.accounts (id) on delete restrict,
  to_account_id uuid not null references public.accounts (id) on delete restrict,
  amount numeric(14, 2) not null,
  description varchar(120),
  occurred_on date not null,
  created_at timestamptz not null default now(),
  constraint ck_account_transfers_amount_positive check (amount > 0),
  constraint ck_account_transfers_distinct_accounts check (from_account_id <> to_account_id),
  constraint ck_account_transfers_description_length
    check (description is null or char_length(description) between 1 and 120)
);

create index ix_account_transfers_user_date on public.account_transfers (user_id, occurred_on);
create index ix_account_transfers_from_date on public.account_transfers (from_account_id, occurred_on);
create index ix_account_transfers_to_date on public.account_transfers (to_account_id, occurred_on);

alter table public.account_transfers enable row level security;

create policy account_transfers_select on public.account_transfers for select to authenticated
  using ((select auth.uid()) = user_id);
create policy account_transfers_insert on public.account_transfers for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy account_transfers_update on public.account_transfers for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy account_transfers_delete on public.account_transfers for delete to authenticated
  using ((select auth.uid()) = user_id);

revoke all on public.account_transfers from anon;

-- ---------------------------------------------------------------------------
-- Saldo de cuenta: + recibido − enviado entre cuentas (RN-02 v1.1)
-- ---------------------------------------------------------------------------
create or replace view public.v_account_balances
with (security_invoker = true) as
select
  a.id,
  a.user_id,
  a.bank,
  a.name,
  a.initial_balance,
  a.created_at,
  (
    a.initial_balance
    + coalesce((
        select sum(case when m.kind = 'income' then m.amount else -m.amount end)
        from public.movements m
        where m.account_id = a.id
      ), 0)
    + coalesce((
        select sum(case when t.direction = 'from_savings' then t.amount else -t.amount end)
        from public.transfers t
        left join public.envelopes e on e.id = t.envelope_id
        left join public.goals g on g.id = t.goal_id
        where coalesce(e.account_id, g.account_id) = a.id
      ), 0)
    + coalesce((
        select sum(at.amount) from public.account_transfers at where at.to_account_id = a.id
      ), 0)
    - coalesce((
        select sum(at.amount) from public.account_transfers at where at.from_account_id = a.id
      ), 0)
  )::numeric(14, 2) as balance
from public.accounts a;
"""

DOWNGRADE_SQL = r"""
create or replace view public.v_account_balances
with (security_invoker = true) as
select
  a.id,
  a.user_id,
  a.bank,
  a.name,
  a.initial_balance,
  a.created_at,
  (
    a.initial_balance
    + coalesce((
        select sum(case when m.kind = 'income' then m.amount else -m.amount end)
        from public.movements m
        where m.account_id = a.id
      ), 0)
    + coalesce((
        select sum(case when t.direction = 'from_savings' then t.amount else -t.amount end)
        from public.transfers t
        left join public.envelopes e on e.id = t.envelope_id
        left join public.goals g on g.id = t.goal_id
        where coalesce(e.account_id, g.account_id) = a.id
      ), 0)
  )::numeric(14, 2) as balance
from public.accounts a;

drop table if exists public.account_transfers;
"""


def upgrade() -> None:
    op.execute(UPGRADE_SQL)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
