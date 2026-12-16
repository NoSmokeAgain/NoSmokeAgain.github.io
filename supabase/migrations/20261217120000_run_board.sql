-- 全台跑點地圖：跑者自填成績與排行榜（貼到 Supabase SQL Editor 執行一次，可重跑）
-- 存「隨機跑者代碼、暱稱、跑點、台灣日期、公里、配速」。日期只用來限制一天一筆，不會對外回傳。
-- 表格不開放直接讀寫，只能走下面的函式；函式不會回傳別人的跑者代碼。
create table if not exists public.run_name (
  runner     uuid primary key,
  name       text not null check (char_length(name) between 1 and 10),
  hidden     boolean not null default false,
  updated_at timestamptz not null default now()
);
create table if not exists public.run_log (
  runner     uuid not null,
  spot       text not null check (spot ~ '^[a-z0-9]{2,24}$'),
  day        date not null,
  km         numeric(5,2) not null check (km between 0.4 and 100),
  pace       integer not null check (pace between 150 and 900), -- 每公里幾秒
  created_at timestamptz not null default now(),
  primary key (runner, spot, day)
);
create index if not exists run_log_spot on public.run_log (spot);
create index if not exists run_log_time on public.run_log (created_at);
alter table public.run_name enable row level security;
alter table public.run_log enable row level security;
revoke all on public.run_name from anon, authenticated;
revoke all on public.run_log from anon, authenticated;

-- 排行榜：p_spot 給跑點 id；給 null 是全台（只比總公里）。p_runner 用來標出「你」，可不給。
-- 總公里：累積公里多的在前，同分比最快配速。最快配速：只算單次 3 公里以上，同分比總公里。
create or replace function public.run_board(p_spot text, p_runner uuid default null) returns jsonb
language sql stable security definer set search_path = public as $$
  with g as (
    select l.runner, n.name, sum(l.km) km, min(l.pace) anyp, min(l.pace) filter (where l.km >= 3) p
    from run_log l join run_name n using (runner)
    where (p_spot is null or l.spot = p_spot) and (not n.hidden or l.runner = p_runner)
    group by l.runner, n.name
  ), r as (
    select *, rank() over (order by km desc, anyp) rk,
      case when p is not null then rank() over (order by p nulls last, km desc) end rp
    from g
  )
  select jsonb_build_object(
    'n', (select count(*) from r),
    'km', coalesce((select jsonb_agg(jsonb_build_object('r', rk, 'n', name, 'v', km, 'me', coalesce(runner = p_runner, false)) order by rk, name)
                    from (select * from r order by rk, name limit 10) a), '[]'::jsonb),
    'pace', case when p_spot is null then '[]'::jsonb else coalesce((select jsonb_agg(jsonb_build_object('r', rp, 'n', name, 'v', p, 'me', coalesce(runner = p_runner, false)) order by rp, name)
                    from (select * from r where p is not null order by rp, name limit 10) b), '[]'::jsonb) end,
    'me', (select jsonb_build_object('km', km, 'rk', rk, 'p', p, 'rp', rp) from r where runner = p_runner),
    'name', (select name from run_name where runner = p_runner),
    'today', (select jsonb_build_object('km', km, 'p', pace) from run_log where runner = p_runner and spot = p_spot and day = (now() at time zone 'Asia/Taipei')::date))
$$;

-- 送出今天的成績；同一跑點同一天再送會蓋掉，不會重複加。成功回傳最新排行。
create or replace function public.run_post(p_runner uuid, p_spot text, p_km numeric, p_pace integer, p_name text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  d date := (now() at time zone 'Asia/Taipei')::date;
  nm text := btrim(regexp_replace(normalize(coalesce(p_name, ''), NFKC), '[[:cntrl:][:space:]​-‏‪-‮⁠-⁩﻿]+', ' ', 'g'));
begin
  if p_runner is null or p_spot is null or p_spot !~ '^[a-z0-9]{2,24}$' or p_km is null or p_pace is null then return jsonb_build_object('error', 'bad'); end if;
  if char_length(nm) not between 1 and 10 or nm ~* '[<>]|https?:|www\.|\.(com|tw|net)' then return jsonb_build_object('error', 'name'); end if;
  if round(p_km, 2) not between 0.4 and 100 then return jsonb_build_object('error', 'km'); end if;
  if p_pace not between 150 and 900 then return jsonb_build_object('error', 'pace'); end if;
  perform pg_advisory_xact_lock(hashtextextended(p_runner::text, 7));
  if (select count(*) from run_log where created_at > now() - interval '1 minute') >= 300 then return jsonb_build_object('error', 'busy'); end if;
  if (select coalesce(sum(km), 0) from run_log where runner = p_runner and day = d and spot <> p_spot) + p_km > 100 then return jsonb_build_object('error', 'day'); end if;
  insert into run_name (runner, name) values (p_runner, nm)
    on conflict (runner) do update set name = excluded.name, updated_at = now() where run_name.name <> excluded.name;
  insert into run_log (runner, spot, day, km, pace) values (p_runner, p_spot, d, round(p_km, 2), p_pace)
    on conflict (runner, spot, day) do update set km = excluded.km, pace = excluded.pace, created_at = now();
  return run_board(p_spot, p_runner);
end $$;

-- 跑者自己刪除：給跑點＝刪今天那筆；不給跑點＝刪掉全部成績和暱稱
create or replace function public.run_drop(p_runner uuid, p_spot text default null) returns jsonb
language plpgsql security definer set search_path = public as $$
begin
  if p_runner is null then return jsonb_build_object('error', 'bad'); end if;
  if p_spot is null then
    delete from run_log where runner = p_runner;
    delete from run_name where runner = p_runner and not hidden;
  else
    delete from run_log where runner = p_runner and spot = p_spot and day = (now() at time zone 'Asia/Taipei')::date;
  end if;
  return run_board(p_spot, p_runner);
end $$;

revoke all on function public.run_board(text, uuid) from public, anon, authenticated;
revoke all on function public.run_post(uuid, text, numeric, integer, text) from public, anon, authenticated;
revoke all on function public.run_drop(uuid, text) from public, anon, authenticated;
grant execute on function public.run_board(text, uuid) to anon, authenticated;
grant execute on function public.run_post(uuid, text, numeric, integer, text) to anon, authenticated;
grant execute on function public.run_drop(uuid, text) to anon, authenticated;

-- ── 管理用（要用時才把下面某一行拿掉「-- 」單獨執行）──
-- 看最近的成績：
-- select n.name, l.spot, l.day, l.km, l.pace/60||':'||lpad((l.pace%60)::text,2,'0') pace, n.hidden, l.runner from run_log l join run_name n using (runner) order by l.created_at desc limit 50;
-- 把亂填的人從榜上藏起來（換成他的暱稱）：
-- update run_name set hidden = true where name = '暱稱';
