-- 全台跑點地圖：每個跑點多少人跑過（貼到 Supabase SQL Editor 執行一次）
-- 只存「隨機跑者代碼＋跑點」，沒有姓名、日期、位置。表格不開放直接讀寫，只能走下面兩個函式。
create table if not exists public.run_done (
  runner     uuid not null,
  spot       text not null check (spot ~ '^[a-z0-9]{2,24}$'),
  created_at timestamptz not null default now(),
  primary key (runner, spot)
);
create index if not exists run_done_spot on public.run_done (spot);
create index if not exists run_done_time on public.run_done (created_at);
alter table public.run_done enable row level security;
revoke all on public.run_done from anon, authenticated;

-- 回傳 {"total": 跑者數, "spots": {"跑點id": 人數}}
create or replace function public.run_counts() returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object(
    'total', (select count(distinct runner) from run_done),
    'spots', coalesce((select jsonb_object_agg(spot, n) from (select spot, count(*) n from run_done group by spot) t), '{}'::jsonb))
$$;

-- 送出這次新增與取消的跑點，重送不會重複計算；成功回傳最新人數
create or replace function public.run_sync(p_runner uuid, p_add text[], p_del text[]) returns jsonb
language plpgsql security definer set search_path = public as $$
begin
  if p_runner is null or coalesce(cardinality(p_add), 0) > 300 or coalesce(cardinality(p_del), 0) > 300 then return jsonb_build_object('error', 'bad'); end if;
  delete from run_done where runner = p_runner and spot = any(coalesce(p_del, '{}'));
  if coalesce(cardinality(p_add), 0) > 0 then
    if (select count(*) from run_done where created_at > now() - interval '1 minute') >= 2000 then return jsonb_build_object('error', 'busy'); end if;
    if (select count(*) from run_done where runner = p_runner) + cardinality(p_add) > 600 then return jsonb_build_object('error', 'bad'); end if;
    insert into run_done (runner, spot)
      select p_runner, s from (select distinct unnest(p_add) s) t where s ~ '^[a-z0-9]{2,24}$'
      on conflict do nothing;
  end if;
  return run_counts();
end $$;

revoke all on function public.run_counts() from public, anon, authenticated;
revoke all on function public.run_sync(uuid, text[], text[]) from public, anon, authenticated;
grant execute on function public.run_counts() to anon, authenticated;
grant execute on function public.run_sync(uuid, text[], text[]) to anon, authenticated;
