"""Modelo de datos v1 de Montra (Especificación Técnica, aprobado por Luis).

Incluye: tipos enumerados, tablas, restricciones, índices, trigger set_updated_at,
RLS por user_id, vistas de saldos y datos iniciales de categorías.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-11
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


UPGRADE_SQL = r"""
-- ---------------------------------------------------------------------------
-- Tipos enumerados
-- ---------------------------------------------------------------------------
create type public.bank_code as enum ('BN', 'BAC');
create type public.movement_kind as enum ('income', 'expense');
create type public.transfer_direction as enum ('to_savings', 'from_savings');
create type public.goal_status as enum ('active', 'closed');

-- ---------------------------------------------------------------------------
-- Trigger updated_at
-- ---------------------------------------------------------------------------
create function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- accounts: cuentas principales (BN y Planilla del BAC)
-- ---------------------------------------------------------------------------
create table public.accounts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  bank public.bank_code not null,
  name varchar(60) not null,
  initial_balance numeric(14, 2) not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint ck_accounts_name_not_blank check (length(btrim(name)) > 0),
  constraint ck_accounts_initial_balance_non_negative check (initial_balance >= 0),
  constraint uq_accounts_user_bank unique (user_id, bank)
);

-- ---------------------------------------------------------------------------
-- categories: lista fija y global
-- ---------------------------------------------------------------------------
create table public.categories (
  id integer generated always as identity primary key,
  kind public.movement_kind not null,
  name varchar(60) not null,
  sort_order smallint not null,
  constraint ck_categories_name_not_blank check (length(btrim(name)) > 0),
  constraint uq_categories_kind_name unique (kind, name),
  constraint uq_categories_id_kind unique (id, kind)
);

-- ---------------------------------------------------------------------------
-- movements: ingresos y gastos
-- ---------------------------------------------------------------------------
create table public.movements (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  account_id uuid not null references public.accounts (id) on delete restrict,
  kind public.movement_kind not null,
  amount numeric(14, 2) not null,
  category_id integer not null,
  description varchar(120),
  occurred_on date not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint ck_movements_amount_positive check (amount > 0),
  constraint ck_movements_description_length
    check (description is null or char_length(description) between 1 and 120),
  constraint fk_movements_category_kind foreign key (category_id, kind)
    references public.categories (id, kind) on delete restrict
);

create index ix_movements_user_date on public.movements (user_id, occurred_on);
create index ix_movements_account_date on public.movements (account_id, occurred_on);
create index ix_movements_category on public.movements (category_id);

-- ---------------------------------------------------------------------------
-- envelopes: sobres del BN
-- ---------------------------------------------------------------------------
create table public.envelopes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  account_id uuid not null references public.accounts (id) on delete restrict,
  name varchar(60) not null,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint ck_envelopes_name_not_blank check (length(btrim(name)) > 0)
);

create unique index uq_envelopes_account_active_name
  on public.envelopes (account_id, lower(name)) where deleted_at is null;
create index ix_envelopes_account on public.envelopes (account_id);
create index ix_envelopes_user on public.envelopes (user_id);

-- ---------------------------------------------------------------------------
-- goals: objetivos del BAC
-- ---------------------------------------------------------------------------
create table public.goals (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  account_id uuid not null references public.accounts (id) on delete restrict,
  name varchar(60) not null,
  target_date date,
  status public.goal_status not null default 'active',
  closed_at timestamptz,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint ck_goals_name_not_blank check (length(btrim(name)) > 0),
  constraint ck_goals_closed_at_matches_status
    check ((status = 'closed') = (closed_at is not null)),
  constraint ck_goals_closed_not_deleted
    check (not (status = 'closed' and deleted_at is not null))
);

create unique index uq_goals_account_active_name
  on public.goals (account_id, lower(name)) where deleted_at is null;
create index ix_goals_account on public.goals (account_id);
create index ix_goals_user on public.goals (user_id);

-- ---------------------------------------------------------------------------
-- transfers: transferencias internas (no se editan)
-- ---------------------------------------------------------------------------
create table public.transfers (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  envelope_id uuid references public.envelopes (id) on delete restrict,
  goal_id uuid references public.goals (id) on delete restrict,
  direction public.transfer_direction not null,
  amount numeric(14, 2) not null,
  occurred_on date not null,
  closes_goal boolean not null default false,
  created_at timestamptz not null default now(),
  constraint ck_transfers_amount_positive check (amount > 0),
  constraint ck_transfers_exactly_one_target
    check ((envelope_id is null) <> (goal_id is null)),
  constraint ck_transfers_closes_goal_shape
    check (not closes_goal or (goal_id is not null and direction = 'from_savings'))
);

create index ix_transfers_envelope_date on public.transfers (envelope_id, occurred_on);
create index ix_transfers_goal_date on public.transfers (goal_id, occurred_on);
create index ix_transfers_user_date on public.transfers (user_id, occurred_on);
create unique index uq_transfers_goal_closing
  on public.transfers (goal_id) where closes_goal;

-- ---------------------------------------------------------------------------
-- Triggers updated_at
-- ---------------------------------------------------------------------------
create trigger trg_accounts_updated_at before update on public.accounts
  for each row execute function public.set_updated_at();
create trigger trg_movements_updated_at before update on public.movements
  for each row execute function public.set_updated_at();
create trigger trg_envelopes_updated_at before update on public.envelopes
  for each row execute function public.set_updated_at();
create trigger trg_goals_updated_at before update on public.goals
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
alter table public.accounts enable row level security;
alter table public.movements enable row level security;
alter table public.envelopes enable row level security;
alter table public.goals enable row level security;
alter table public.transfers enable row level security;
alter table public.categories enable row level security;

create policy accounts_select on public.accounts for select to authenticated
  using ((select auth.uid()) = user_id);
create policy accounts_insert on public.accounts for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy accounts_update on public.accounts for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy accounts_delete on public.accounts for delete to authenticated
  using ((select auth.uid()) = user_id);

create policy movements_select on public.movements for select to authenticated
  using ((select auth.uid()) = user_id);
create policy movements_insert on public.movements for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy movements_update on public.movements for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy movements_delete on public.movements for delete to authenticated
  using ((select auth.uid()) = user_id);

create policy envelopes_select on public.envelopes for select to authenticated
  using ((select auth.uid()) = user_id);
create policy envelopes_insert on public.envelopes for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy envelopes_update on public.envelopes for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy envelopes_delete on public.envelopes for delete to authenticated
  using ((select auth.uid()) = user_id);

create policy goals_select on public.goals for select to authenticated
  using ((select auth.uid()) = user_id);
create policy goals_insert on public.goals for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy goals_update on public.goals for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy goals_delete on public.goals for delete to authenticated
  using ((select auth.uid()) = user_id);

create policy transfers_select on public.transfers for select to authenticated
  using ((select auth.uid()) = user_id);
create policy transfers_insert on public.transfers for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy transfers_update on public.transfers for update to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy transfers_delete on public.transfers for delete to authenticated
  using ((select auth.uid()) = user_id);

create policy categories_select on public.categories for select to authenticated
  using (true);

-- Privilegios: anon no toca nada; categories es solo lectura.
revoke all on public.accounts, public.movements, public.envelopes, public.goals,
  public.transfers, public.categories from anon;
revoke insert, update, delete, truncate on public.categories from authenticated;

-- ---------------------------------------------------------------------------
-- Vistas de saldos (security_invoker: respetan el RLS de quien consulta)
-- ---------------------------------------------------------------------------
create view public.v_envelope_balances
with (security_invoker = true) as
select
  e.id,
  e.user_id,
  e.account_id,
  e.name,
  e.deleted_at,
  e.created_at,
  coalesce(sum(case when t.direction = 'to_savings' then t.amount else -t.amount end), 0)::numeric(14, 2)
    as balance
from public.envelopes e
left join public.transfers t on t.envelope_id = e.id
group by e.id;

create view public.v_goal_balances
with (security_invoker = true) as
select
  g.id,
  g.user_id,
  g.account_id,
  g.name,
  g.target_date,
  g.status,
  g.closed_at,
  g.deleted_at,
  g.created_at,
  coalesce(sum(case when t.direction = 'to_savings' then t.amount else -t.amount end), 0)::numeric(14, 2)
    as balance
from public.goals g
left join public.transfers t on t.goal_id = g.id
group by g.id;

create view public.v_account_balances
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

revoke all on public.v_envelope_balances, public.v_goal_balances, public.v_account_balances from anon;
revoke insert, update, delete, truncate on public.v_envelope_balances, public.v_goal_balances,
  public.v_account_balances from authenticated;

-- ---------------------------------------------------------------------------
-- Datos iniciales de categorías
-- ---------------------------------------------------------------------------
insert into public.categories (kind, name, sort_order) values
  ('income', 'Salario', 1),
  ('income', 'Trabajo independiente', 2),
  ('income', 'Intereses', 3),
  ('income', 'Regalos', 4),
  ('income', 'Otros ingresos', 5),
  ('expense', 'Alimentación', 1),
  ('expense', 'Transporte', 2),
  ('expense', 'Combustible', 3),
  ('expense', 'Vivienda y servicios', 4),
  ('expense', 'Salud', 5),
  ('expense', 'Educación', 6),
  ('expense', 'Entretenimiento y salidas', 7),
  ('expense', 'Compras personales', 8),
  ('expense', 'Suscripciones', 9),
  ('expense', 'Marchamo y seguros', 10),
  ('expense', 'Otros gastos', 11);
"""

# La tabla de versiones de Alembic vive en public: se protege igual que el resto.
PROTECT_ALEMBIC_SQL = r"""
alter table public.alembic_version enable row level security;
revoke all on public.alembic_version from anon, authenticated;
"""

DOWNGRADE_SQL = r"""
drop view if exists public.v_account_balances;
drop view if exists public.v_goal_balances;
drop view if exists public.v_envelope_balances;
drop table if exists public.transfers;
drop table if exists public.goals;
drop table if exists public.envelopes;
drop table if exists public.movements;
drop table if exists public.categories;
drop table if exists public.accounts;
drop function if exists public.set_updated_at();
drop type if exists public.goal_status;
drop type if exists public.transfer_direction;
drop type if exists public.movement_kind;
drop type if exists public.bank_code;
"""


def upgrade() -> None:
    op.execute(UPGRADE_SQL)
    op.execute(PROTECT_ALEMBIC_SQL)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
