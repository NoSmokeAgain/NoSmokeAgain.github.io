-- 籌碼選股：總瀏覽人數（不重複訪客；瀏覽器自己產生的匿名 id，不含個資）
-- 在 Supabase 後台 → SQL Editor 貼上整段執行一次即可。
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
