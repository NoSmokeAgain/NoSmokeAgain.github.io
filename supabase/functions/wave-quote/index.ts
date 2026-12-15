// 波浪點位：即時報價與歷史日K（證交所、櫃買中心的資料不能從網頁直接讀，經這裡轉一手）
// GET ?q=quote&codes=t00,2330,6488   → 即時成交價（加權指數代號 t00）
// GET ?q=hist&code=6488&months=14    → 近 N 個月日K [[日期,開,高,低,收,量(張)],...]
// 不需要任何 secrets。
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "content-type, apikey, authorization",
  "Access-Control-Allow-Methods": "GET, OPTIONS",
};
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) wave-quote";
const reply = (body: unknown, status = 200, maxAge = 0) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { ...CORS, "Content-Type": "application/json", "Cache-Control": `public, max-age=${maxAge}` },
  });

const num = (s: unknown) => {
  const v = parseFloat(String(s ?? "").replace(/,/g, ""));
  return Number.isFinite(v) ? v : null;
};
const firstPrice = (s: string) => num(String(s ?? "").split("_")[0]);
const rocDate = (s: string) => {
  const [y, m, d] = s.trim().split(/[\/-]/).map(Number);
  const yy = y < 1911 ? y + 1911 : y;
  return `${yy}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
};

let cookie = "";
let cookieAt = 0;
async function misCookie() {
  if (cookie && Date.now() - cookieAt < 10 * 60 * 1000) return cookie;
  const r = await fetch("https://mis.twse.com.tw/stock/index.jsp", { headers: { "User-Agent": UA } });
  cookie = (r.headers.get("set-cookie") ?? "").split(";")[0];
  cookieAt = Date.now();
  await r.body?.cancel();
  return cookie;
}

async function mis(chans: string[]) {
  const url = `https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=${chans.join("|")}&json=1&delay=0&_=${Date.now()}`;
  const r = await fetch(url, {
    headers: { "User-Agent": UA, Referer: "https://mis.twse.com.tw/stock/index.jsp", Cookie: await misCookie() },
  });
  const j = await r.json();
  return (j.msgArray ?? []) as Record<string, string>[];
}

async function quote(codes: string[]) {
  const chans = codes.flatMap((c) => (c === "t00" ? ["tse_t00.tw"] : [`tse_${c}.tw`, `otc_${c}.tw`]));
  const out: Record<string, unknown> = {};
  for (let i = 0; i < chans.length; i += 40) {
    for (const x of await mis(chans.slice(i, i + 40))) {
      const last = num(x.z) ?? firstPrice(x.b) ?? firstPrice(x.a) ?? num(x.pz);
      out[x.c] = {
        name: x.n, ex: x.ex, last, open: num(x.o), high: num(x.h), low: num(x.l), prev: num(x.y),
        vol: num(x.v), date: x.d ? `${x.d.slice(0, 4)}-${x.d.slice(4, 6)}-${x.d.slice(6, 8)}` : null, time: x.t,
      };
    }
  }
  return out;
}

const histCache = new Map<string, { at: number; data: unknown }>();

async function twseMonth(code: string, ym: Date) {
  const d = `${ym.getFullYear()}${String(ym.getMonth() + 1).padStart(2, "0")}01`;
  const r = await fetch(`https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY?date=${d}&stockNo=${code}&response=json`,
    { headers: { "User-Agent": UA } });
  const j = await r.json();
  if (j.stat !== "OK" || !j.data?.length) return { bars: [], name: null };
  const f: string[] = j.fields;
  const ix = (k: string) => f.findIndex((x) => x.includes(k));
  const [iv, io, ih, il, ic] = [ix("成交股數"), ix("開盤"), ix("最高"), ix("最低"), ix("收盤")];
  const name = (j.title ?? "").match(/\d+\s+(\S+)\s+各日/)?.[1] ?? null;
  const bars = j.data.map((x: string[]) => {
    const c = num(x[ic]);
    return c == null ? null : [rocDate(x[0]), num(x[io]) ?? c, num(x[ih]) ?? c, num(x[il]) ?? c, c, Math.round((num(x[iv]) ?? 0) / 1000)];
  }).filter(Boolean);
  return { bars, name };
}

async function tpexMonth(code: string, ym: Date) {
  const d = `${ym.getFullYear()}/${String(ym.getMonth() + 1).padStart(2, "0")}/01`;
  const r = await fetch(`https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock?code=${code}&date=${d}&response=json`,
    { headers: { "User-Agent": UA } });
  const j = await r.json();
  const t = j.tables?.[0];
  if (!t?.data?.length) return { bars: [], name: j.name ?? null };
  const f: string[] = t.fields;
  const ix = (k: string) => f.findIndex((x) => x.includes(k));
  const [iv, io, ih, il, ic] = [ix("成交"), ix("開盤"), ix("最高"), ix("最低"), ix("收盤")];
  const bars = t.data.map((x: string[]) => {
    const c = num(x[ic]);
    return c == null ? null : [rocDate(x[0]), num(x[io]) ?? c, num(x[ih]) ?? c, num(x[il]) ?? c, c, Math.round(num(x[iv]) ?? 0)];
  }).filter(Boolean);
  return { bars, name: j.name ?? null };
}

async function hist(code: string, months: number) {
  const key = `${code}:${months}`;
  const hit = histCache.get(key);
  if (hit && Date.now() - hit.at < 30 * 60 * 1000) return hit.data;
  const now = new Date(Date.now() + 8 * 3600e3);
  const ms = Array.from({ length: months }, (_, i) => new Date(now.getUTCFullYear(), now.getUTCMonth() - i, 1)).reverse();
  let fetcher = twseMonth, market = "twse";
  const probe = await twseMonth(code, ms[ms.length - 1]);
  if (!probe.bars.length) {
    fetcher = tpexMonth; market = "tpex";
  }
  const all: unknown[][] = [];
  let name: string | null = market === "twse" ? probe.name : null;
  for (let i = 0; i < ms.length; i += 4) {   // 一次 4 個月，避免被擋
    const got = await Promise.all(ms.slice(i, i + 4).map((m) => fetcher(code, m).catch(() => ({ bars: [], name: null }))));
    for (const g of got) {
      all.push(...g.bars as unknown[][]);
      name = name ?? g.name;
    }
  }
  const seen = new Set<string>();
  const bars = all.filter((b) => !seen.has(b[0] as string) && seen.add(b[0] as string))
    .sort((a, b) => (a[0] as string).localeCompare(b[0] as string));
  const data = { code, name, market, bars };
  if (bars.length) histCache.set(key, { at: Date.now(), data });
  return data;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  const u = new URL(req.url);
  const q = u.searchParams.get("q");
  try {
    if (q === "quote") {
      const codes = (u.searchParams.get("codes") ?? "").split(",").map((s) => s.trim()).filter((s) => /^[0-9A-Za-z]{2,6}$/.test(s)).slice(0, 60);
      if (!codes.length) return reply({ error: "codes 必填" }, 400);
      return reply({ at: new Date().toISOString(), quotes: await quote(codes) }, 200, 5);
    }
    if (q === "hist") {
      const code = u.searchParams.get("code") ?? "";
      if (!/^[0-9A-Za-z]{4,6}$/.test(code)) return reply({ error: "code 格式不對" }, 400);
      const months = Math.min(Math.max(parseInt(u.searchParams.get("months") ?? "14"), 3), 24);
      return reply(await hist(code, months), 200, 600);
    }
    return reply({ error: "q 要是 quote 或 hist" }, 400);
  } catch (e) {
    return reply({ error: String(e) }, 502);
  }
});
