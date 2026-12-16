/* 跑點打卡：想跑／跑過了。個人紀錄存在這台裝置的瀏覽器（localStorage "runlog"）。GA 事件只送「按了一次」和累計數，不送是哪個跑點。
   格式 {"v":1,"s":{"liyu":{"d":"2026-12-16"},"sunmoon":{"w":1}}}，d＝跑過日期、w＝想跑。
   頁面放 <div class="lg" data-log="跑點id"></div> 就會長出按鈕；動態插入後呼叫 RunLog.paint()。 */
(function () {
  "use strict";
  var KEY = "runlog", DAY = /^20\d\d-[01]\d-[0-3]\d$/, ID = /^[a-z0-9]{2,24}$/, subs = [], mem = null, canSave = true;
  function clean(o) {
    var r = {};
    if (o && typeof o === "object") Object.keys(o).forEach(function (k) {
      var x = o[k]; if (!ID.test(k) || !x) return;
      if (DAY.test(x.d)) r[k] = { d: x.d }; else if (x.w) r[k] = { w: 1 };
    });
    return r;
  }
  function load() {
    if (!canSave && mem) return mem;
    try { return clean((JSON.parse(localStorage.getItem(KEY) || "{}") || {}).s); } catch (e) { return mem || {}; }
  }
  /* 跑者人數：只送「隨機代碼＋跑點」到 Supabase（supabase/migrations/20261216200000_run_spots.sql），不送日期。
     送失敗會留在 runq，下次開頁再送。只在正式網域連線。 */
  var API = "https://jcqjuxdfauoogggvmvsb.supabase.co/rest/v1/rpc/", APIKEY = "sb_publishable_lxibDGz3bN4P5lnKFNeraA_9PXimKhn";
  var LIVE = /(^|\.)happydog\.tw$/.test(location.hostname), UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/, num = null, sTimer, busy = false;
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function runner() {
    var r = ls("runid"); if (UUID.test(r || "")) return r;
    var b = crypto.getRandomValues(new Uint8Array(16)); b[6] = b[6] & 15 | 64; b[8] = b[8] & 63 | 128;
    r = Array.prototype.map.call(b, function (x) { return (x + 256).toString(16).slice(1); }).join("").replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, "$1-$2-$3-$4-$5");
    ls("runid", r); return ls("runid") ? r : null;
  }
  function queue() { try { return JSON.parse(ls("runq") || "{}") || {}; } catch (e) { return {}; } }
  function rpc(fn, body) {
    return fetch(API + fn, { method: "POST", headers: { apikey: APIKEY, "Content-Type": "application/json" }, body: JSON.stringify(body), keepalive: true })
      .then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (j) { if (!j || !j.spots) throw "bad"; num = j; numbers(); });
  }
  function sync() {
    if (!LIVE || busy) return;
    var q = queue(), ks = Object.keys(q), id = ks.length && runner();
    if (!id) { if (!num) rpc("run_counts", {}).catch(function () {}); return; }
    busy = true;
    rpc("run_sync", { p_runner: id, p_add: ks.filter(function (k) { return q[k] === 1; }), p_del: ks.filter(function (k) { return q[k] !== 1; }) }).then(function () {
      var n = queue(); ks.forEach(function (k) { if (n[k] === q[k]) delete n[k]; }); ls("runq", JSON.stringify(n)); busy = false;
      if (Object.keys(n).length) sync();
    }).catch(function () { busy = false; if (!num) rpc("run_counts", {}).catch(function () {}); });
  }
  function numbers() {
    if (!num) return;
    document.querySelectorAll("[data-runners]").forEach(function (el) { var n = num.spots[el.dataset.runners] || 0; el.textContent = n ? n.toLocaleString() + " 人跑過" : ""; });
    document.querySelectorAll("[data-runners-total]").forEach(function (el) { el.textContent = num.total >= 10 ? num.total.toLocaleString() + " 位跑者打過卡" : ""; });
  }

  function save(s) {
    var was = load(), q = queue(), ch = false;
    Object.keys(Object.assign({}, was, s)).forEach(function (k) { var a = !!(was[k] && was[k].d), b = !!(s[k] && s[k].d); if (a !== b) { q[k] = b ? 1 : -1; ch = true; } });
    if (ch) { ls("runq", JSON.stringify(q)); clearTimeout(sTimer); sTimer = setTimeout(sync, 900); }
    mem = s;
    try { localStorage.setItem(KEY, JSON.stringify({ v: 1, s: s })); canSave = true; } catch (e) { canSave = false; }
    fire();
  }
  function fire() { paint(); subs.forEach(function (f) { f(); }); }
  function today() { var d = new Date(), p = function (n) { return (n < 10 ? "0" : "") + n; }; return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()); }
  function short(d) { return d.slice(0, 4) === today().slice(0, 4) ? +d.slice(5, 7) + "/" + +d.slice(8) : d.replace(/-/g, "/"); }
  function count() { var s = load(), n = 0; for (var k in s) if (s[k].d) n++; return n; }
  function track(name, p) { try { if (window.gtag) window.gtag("event", name, p); } catch (e) {} }

  function paint() {
    var s = load();
    document.querySelectorAll("[data-log]").forEach(function (el) {
      var x = s[el.dataset.log] || {};
      if (!el.firstChild) el.innerHTML = '<button type="button" data-a="w"></button><button type="button" data-a="d"></button>';
      var w = el.children[0], d = el.children[1];
      w.textContent = x.w ? "已加入想跑" : "想跑"; w.setAttribute("aria-pressed", !!x.w); w.hidden = !!x.d;
      d.textContent = x.d ? "✓ " + short(x.d) + " 跑過了" : "跑過了"; d.setAttribute("aria-pressed", !!x.d);
    });
    numbers();
    document.querySelectorAll("[data-logcount]").forEach(function (el) { el.textContent = count(); });
  }

  var tEl, tTimer;
  function toast(msg, undo) {
    if (!tEl) { tEl = document.createElement("div"); tEl.className = "lgt"; tEl.setAttribute("role", "status"); document.body.appendChild(tEl); }
    tEl.textContent = msg;
    if (undo) { var b = document.createElement("button"); b.type = "button"; b.textContent = "復原"; b.onclick = function () { save(undo); tEl.classList.remove("on"); }; tEl.appendChild(b); }
    tEl.classList.add("on"); clearTimeout(tTimer); tTimer = setTimeout(function () { tEl.classList.remove("on"); }, 5000);
  }

  function act(id, a) {
    var s = load(), old = JSON.parse(JSON.stringify(s)), x = s[id] || {}, msg;
    if (a === "w") {
      if (x.w) { delete s[id]; msg = "已從想跑移除"; } else { s[id] = { w: 1 }; msg = "已加入想跑"; track("run_want"); }
    } else if (x.d) { delete s[id]; msg = "已取消這筆紀錄"; }
    else { s[id] = { d: today() }; }
    var add = s[id] && s[id].d; save(s);
    if (add) { msg = "第 " + count() + " 個跑點，記下來了"; track("run_done", { total: count() }); }
    if (!canSave) msg = "這個瀏覽器不讓網頁存資料，關掉後紀錄會不見";
    toast(msg, old);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-log] button"); if (b) act(b.parentNode.dataset.log, b.dataset.a);
  });
  window.addEventListener("pagehide", function () { if (Object.keys(queue()).length) sync(); });
  window.addEventListener("storage", function (e) { if (e.key === KEY) fire(); });

  window.RunLog = {
    runner: runner, adopt: function (r) { if (UUID.test(r || "") && !count()) ls("runid", r); }, get: load, act: act, count: count, paint: paint, toast: toast, short: short, today: today, track: track,
    on: function (f) { subs.push(f); },
    setDate: function (id, d) { if (!DAY.test(d) || d > today()) return false; var s = load(); s[id] = { d: d }; save(s); return true; },
    encode: function () { var s = load(); return Object.keys(s).map(function (k) { return k + "." + (s[k].d ? s[k].d.slice(2).replace(/-/g, "") : "w"); }).join("~"); },
    decode: function (t, known) {
      var o = {}; String(t).split("~").slice(0, 500).forEach(function (p) {
        var a = p.split("."), m = /^(\d\d)(\d\d)(\d\d)$/.exec(a[1] || ""); if (known && known.indexOf(a[0]) < 0) return;
        o[a[0]] = m ? { d: "20" + m[1] + "-" + m[2] + "-" + m[3] } : a[1] === "w" ? { w: 1 } : null;
      }); return clean(o);
    },
    /* 合併：跑過的蓋過想跑的，同一點留較早的日期 */
    merge: function (o) { var s = load(); Object.keys(o).forEach(function (k) { var a = s[k], b = o[k]; if (!a || (!a.d && b.d) || (a.d && b.d && b.d < a.d)) s[k] = b; }); save(s); }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  function start() { paint(); sync(); }
})();
