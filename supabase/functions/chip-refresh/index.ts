// 籌碼選股：手動觸發 GitHub Actions 更新資料。
// POST {action:"status"}                  → 最近一次執行狀態（公開資訊，不需密碼）
// POST {action:"run", password:"..."}     → 觸發 update-chips.yml（需密碼；一小時內有跑過就拒絕）
// 需要的 secrets：GITHUB_TOKEN（只給這個 repo 的 Actions 讀寫權限）、CHIP_ADMIN_PASSWORD
const REPO = "NoSmokeAgain/NoSmokeAgain.github.io";
const WORKFLOW = "update-chips.yml";
const COOLDOWN_MIN = 60;

const CORS = {
  "Access-Control-Allow-Origin": "https://happydog.tw",
  "Access-Control-Allow-Headers": "content-type, apikey, authorization",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const reply = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });

async function gh(path: string, init: RequestInit = {}) {
  return await fetch(`https://api.github.com/repos/${REPO}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${Deno.env.get("GITHUB_TOKEN")}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "chip-refresh",
      ...(init.headers ?? {}),
    },
  });
}

async function latestRun() {
  const r = await gh(`/actions/workflows/${WORKFLOW}/runs?per_page=1`);
  if (!r.ok) return null;
  const run = (await r.json()).workflow_runs?.[0];
  if (!run) return null;
  return { status: run.status, conclusion: run.conclusion, event: run.event,
           created_at: run.created_at, updated_at: run.updated_at, url: run.html_url };
}

// 固定時間比對，避免用回應時間猜密碼
function same(a: string, b: string) {
  const x = new TextEncoder().encode(a), y = new TextEncoder().encode(b);
  let d = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) d |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return d === 0;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
  if (req.method !== "POST") return reply({ error: "method" }, 405);
  const pass = Deno.env.get("CHIP_ADMIN_PASSWORD"), token = Deno.env.get("GITHUB_TOKEN");
  if (!pass || !token) return reply({ error: "not_configured" }, 503);

  let body: { action?: string; password?: string } = {};
  try { body = await req.json(); } catch { /* 空的 */ }

  const last = await latestRun();
  if (body.action !== "run") return reply({ last });

  if (typeof body.password !== "string" || !same(body.password, pass)) {
    await new Promise((r) => setTimeout(r, 1500)); // 拖慢暴力猜測
    return reply({ error: "password" }, 401);
  }
  if (last && (last.status === "queued" || last.status === "in_progress")) {
    return reply({ error: "running", last }, 409);
  }
  if (last) {
    const next = new Date(last.created_at).getTime() + COOLDOWN_MIN * 60_000;
    if (Date.now() < next) return reply({ error: "cooldown", next: new Date(next).toISOString(), last }, 429);
  }
  const r = await gh(`/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST", body: JSON.stringify({ ref: "main" }),
  });
  if (r.status !== 204 && r.status !== 200) return reply({ error: "github", status: r.status }, 502);
  return reply({ ok: true });
});
