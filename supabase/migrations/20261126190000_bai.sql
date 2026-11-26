-- 全台股民一起拜：多空功德（貼到 Supabase SQL Editor 執行一次）
-- 每個交易日一列總數；個股、玩家各自累加。網頁只能呼叫下面四個函式。

create table if not exists public.bai_day (
  day text primary key,                 -- 交易日，例如 20261127
  up bigint not null default 0,         -- 祈福總數
  down bigint not null default 0,       -- 放空總數
  players int not null default 0,
  target int not null default 888888,   -- 淨功德滿這個數 = 漲停 +10%
  chosen jsonb,                         -- 衝破漲停的那一位
  crashed jsonb,                        -- 跌破跌停的那一位
  updated_at timestamptz not null default now()
);
create table if not exists public.bai_stock (
  day text not null,
  code text not null,
  u bigint not null default 0,
  d bigint not null default 0,
  primary key (day, code)
);
create table if not exists public.bai_player (
  day text not null,
  player uuid not null,
  nickname text not null,
  stock text not null,
  up bigint not null default 0,
  down bigint not null default 0,
  total bigint not null default 0,
  updated_at timestamptz not null default now(),
  primary key (day, player)
);
create index if not exists bai_player_rank on public.bai_player (day, total desc);
create index if not exists bai_stock_day on public.bai_stock (day);

alter table public.bai_day enable row level security;
alter table public.bai_stock enable row level security;
alter table public.bai_player enable row level security;
revoke all on public.bai_day, public.bai_stock, public.bai_player from anon, authenticated;

-- 合法的交易日：今天前後 7 天內（台北時間）
create or replace function public.bai_ok_day(p_day text) returns boolean
language sql stable set search_path = public as $$
  select p_day ~ '^\d{8}$'
     and to_date(p_day, 'YYYYMMDD') between (now() at time zone 'Asia/Taipei')::date - 7
                                        and (now() at time zone 'Asia/Taipei')::date + 7
$$;

create or replace function public.bai_state(p_day text) returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'up', coalesce(d.up, 0), 'down', coalesce(d.down, 0), 'players', coalesce(d.players, 0),
    'target', coalesce(d.target, 888888), 'chosen', d.chosen, 'crashed', d.crashed,
    'stocks', coalesce((select jsonb_object_agg(s.code, jsonb_build_object('u', s.u, 'd', s.d))
                          from (select * from bai_stock where day = p_day order by (u + d) desc limit 40) s), '{}'::jsonb))
  from (select 1) one left join bai_day d on d.day = p_day
$$;

-- 一次送出最近 1.5 秒內敲的數量：up、down 各 0～60
create or replace function public.bai_add(p_day text, p_player uuid, p_nickname text, p_stock text, p_up int, p_down int)
returns jsonb
language plpgsql volatile security definer set search_path = public as $$
declare n text; lowered text; st text; d bai_day; before bigint; after bigint; me jsonb; is_new boolean;
begin
  if not bai_ok_day(p_day) or p_player is null then return jsonb_build_object('err','bad_day'); end if;
  if p_up is null or p_down is null or p_up < 0 or p_down < 0 or p_up > 60 or p_down > 60 or p_up + p_down = 0 then
    return jsonb_build_object('err','bad_count'); end if;
  n := btrim(regexp_replace(coalesce(p_nickname, ''), '[[:cntrl:]]', '', 'g'));
  if char_length(n) < 1 or char_length(n) > 20 then return jsonb_build_object('err','bad_name'); end if;
  lowered := lower(regexp_replace(n, '[[:space:][:punct:]]', '', 'g'));
  if exists (select 1 from lb_blocked_words w where position(w.word in lowered) > 0) then return jsonb_build_object('err','bad_name'); end if;
  st := upper(coalesce(p_stock, ''));
  if st !~ '^(TAIEX|\d{4,6}[A-Z]?)$' then return jsonb_build_object('err','bad_stock'); end if;
  if exists (select 1 from bai_player where day = p_day and player = p_player and updated_at > now() - interval '1 second') then
    return jsonb_build_object('err','too_fast'); end if;

  insert into bai_day (day) values (p_day) on conflict (day) do nothing;
  select * into d from bai_day where day = p_day for update;
  before := d.up - d.down;
  after := before + p_up - p_down;
  me := jsonb_build_object('uid', p_player, 'name', n, 'stock', st, 'at', (extract(epoch from now()) * 1000)::bigint);
  is_new := not exists (select 1 from bai_player where day = p_day and player = p_player);
  update bai_day set
    up = up + p_up, down = down + p_down,
    players = players + case when is_new then 1 else 0 end,
    chosen  = case when chosen  is null and before <  target and after >=  target then me else chosen end,
    crashed = case when crashed is null and before > -target and after <= -target then me else crashed end,
    updated_at = now()
  where day = p_day;

  insert into bai_stock (day, code, u, d) values (p_day, st, p_up, p_down)
    on conflict (day, code) do update set u = bai_stock.u + excluded.u, d = bai_stock.d + excluded.d;
  insert into bai_player (day, player, nickname, stock, up, down, total) values (p_day, p_player, n, st, p_up, p_down, p_up + p_down)
    on conflict (day, player) do update set nickname = excluded.nickname, stock = excluded.stock,
      up = bai_player.up + excluded.up, down = bai_player.down + excluded.down, total = bai_player.total + excluded.total, updated_at = now();

  return bai_state(p_day);
end $$;

create or replace function public.bai_top(p_day text, p_player uuid, p_limit int default 20)
returns table (rank bigint, nickname text, stock text, up bigint, down bigint, is_me boolean)
language sql stable security definer set search_path = public as $$
  select row_number() over (order by p.total desc, p.updated_at), p.nickname, p.stock, p.up, p.down, p.player = p_player
  from bai_player p where p.day = p_day
  order by p.total desc, p.updated_at
  limit least(greatest(coalesce(p_limit, 20), 1), 50)
$$;

create or replace function public.bai_my(p_day text, p_player uuid)
returns table (my_rank bigint, up bigint, down bigint)
language sql stable security definer set search_path = public as $$
  select (select count(*) + 1 from bai_player o where o.day = p_day and o.total > me.total), me.up, me.down
  from bai_player me where me.day = p_day and me.player = p_player
$$;

revoke all on function public.bai_ok_day(text), public.bai_state(text), public.bai_add(text, uuid, text, text, int, int),
  public.bai_top(text, uuid, int), public.bai_my(text, uuid) from public, anon, authenticated;
grant execute on function public.bai_state(text), public.bai_add(text, uuid, text, text, int, int),
  public.bai_top(text, uuid, int), public.bai_my(text, uuid) to anon, authenticated;
