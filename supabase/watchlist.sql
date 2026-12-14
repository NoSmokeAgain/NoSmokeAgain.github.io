-- 籌碼選股：自選股（Google 登入後使用）
-- 在 Supabase 後台 → SQL Editor 貼上整段執行一次即可。

-- 會員方案（之後付費功能用；沒有資料就是免費版）
create table if not exists public.chip_plans (
  user_id uuid primary key references auth.users(id) on delete cascade,
  tier text not null default 'free',            -- free / pro
  updated_at timestamptz not null default now()
);
alter table public.chip_plans enable row level security;
drop policy if exists "read own plan" on public.chip_plans;
create policy "read own plan" on public.chip_plans for select using (auth.uid() = user_id);

-- 自選股
create table if not exists public.chip_watchlist (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  code text not null check (code ~ '^[0-9A-Z]{4,6}$'),
  created_at timestamptz not null default now(),
  primary key (user_id, code)
);
alter table public.chip_watchlist enable row level security;
drop policy if exists "own rows select" on public.chip_watchlist;
drop policy if exists "own rows insert" on public.chip_watchlist;
drop policy if exists "own rows delete" on public.chip_watchlist;
create policy "own rows select" on public.chip_watchlist for select using (auth.uid() = user_id);
create policy "own rows insert" on public.chip_watchlist for insert with check (auth.uid() = user_id);
create policy "own rows delete" on public.chip_watchlist for delete using (auth.uid() = user_id);

-- 上限：免費 10 檔、pro 50 檔（在資料庫擋，前端改不掉）
create or replace function public.chip_watchlist_limit() returns trigger
language plpgsql security definer set search_path = public as $$
declare lim int; n int;
begin
  select case when tier = 'pro' then 50 else 10 end into lim from chip_plans where user_id = new.user_id;
  lim := coalesce(lim, 10);
  select count(*) into n from chip_watchlist where user_id = new.user_id;
  if n >= lim then
    raise exception 'watchlist_limit:%', lim using errcode = 'P0001';
  end if;
  return new;
end $$;
drop trigger if exists chip_watchlist_limit on public.chip_watchlist;
create trigger chip_watchlist_limit before insert on public.chip_watchlist
  for each row execute function public.chip_watchlist_limit();

-- 瀏覽人數（不重複訪客；瀏覽器自己產生的匿名 id，不含個資）
create table if not exists public.chip_visitors (
  vid text primary key check (length(vid) between 8 and 64),
  first_seen timestamptz not null default now()
);
alter table public.chip_visitors enable row level security;   -- 不開放直接讀寫，只能透過下面的函式
create or replace function public.chip_hit(vid text) returns bigint
language plpgsql security definer set search_path = public as $$
begin
  insert into chip_visitors(vid) values (vid) on conflict do nothing;
  return (select count(*) from chip_visitors);
end $$;
grant execute on function public.chip_hit(text) to anon, authenticated;
