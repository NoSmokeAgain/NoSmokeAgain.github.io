-- 今日 ETF Top 10：按讚功能（在 Supabase → SQL Editor 執行一次）
create table if not exists public.etf_likes (
  code       text        not null check (char_length(code) between 4 and 8),
  client_id  uuid        not null,
  created_at timestamptz not null default now(),
  primary key (code, client_id)
);

alter table public.etf_likes enable row level security;
-- 不開放直接讀寫表格，只透過下面兩個函式

-- 各檔按讚數
create or replace function public.etf_like_counts()
returns table(code text, n bigint)
language sql security definer set search_path = public as $$
  select code, count(*) from public.etf_likes group by code;
$$;

-- 按讚 / 取消讚，回傳該檔最新讚數
create or replace function public.etf_toggle_like(p_code text, p_client uuid)
returns bigint
language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from public.etf_likes where code = p_code and client_id = p_client) then
    delete from public.etf_likes where code = p_code and client_id = p_client;
  else
    insert into public.etf_likes(code, client_id) values (p_code, p_client);
  end if;
  return (select count(*) from public.etf_likes where code = p_code);
end;
$$;

revoke all on public.etf_likes from anon, authenticated;
grant execute on function public.etf_like_counts() to anon, authenticated;
grant execute on function public.etf_toggle_like(text, uuid) to anon, authenticated;
