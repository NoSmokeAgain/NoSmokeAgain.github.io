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
    numbers(); boards();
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
    if (add) { openForm(id); msg = "第 " + count() + " 個跑點，記下來了"; track("run_done", { total: count() }); }
    if (!canSave) msg = "這個瀏覽器不讓網頁存資料，關掉後紀錄會不見";
    toast(msg, old);
  }
  /* 排行榜：跑者自填公里和配速（supabase/migrations/20261217120000_run_board.sql）。
     打卡按鈕後面自動長出來；縣市頁先收合，點開才讀。<div data-board="all"></div> 是全台總公里。
     資料庫讀不到時整塊不顯示，打卡照常能用。 */
  var ERR = { name: "暱稱 1～10 個字，不能放網址", km: "公里數填 0.4～100", pace: "配速填 2:30～15:00", day: "今天加起來超過 100 公里了", busy: "現在太多人在送，等一分鐘再試" };
  function call(fn, body) {
    return fetch(API + fn, { method: "POST", headers: { apikey: APIKEY, "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { if (!r.ok) throw r.status; return r.json(); });
  }
  function E(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function B(cls, txt, fn) { var b = E("button", cls, txt); b.type = "button"; b.onclick = fn; return b; }
  var pc = function (s) { return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2); }, kmf = function (v) { return (+v).toLocaleString("en", { maximumFractionDigits: 1 }); };
  function boards() {
    if (!LIVE) return;
    document.querySelectorAll("[data-log]").forEach(function (el) {
      var id = el.dataset.log, n = el.nextElementSibling; if (n && n.dataset.board === id) return;
      var w = E("div", "bd"); w.dataset.board = id; el.after(w);
      if (el.closest("#detail")) mount(w); else w.append(B("bdo", "排行榜", function () { mount(w); }));
    });
    document.querySelectorAll('[data-board="all"]').forEach(function (w) { if (!w._s) mount(w); });
  }
  function mount(w, form) {
    if (w._s) { if (form) { w._s.form = true; draw(w); } return; }
    var spot = w.dataset.board === "all" ? null : w.dataset.board, st = w._s = { spot: spot, tab: "km", form: !!form, data: null };
    // 快速切換跑點時，只有停留的那個才讀
    setTimeout(function () {
      if (!w.isConnected) { w._s = null; return; }
      call("run_board", { p_spot: spot, p_runner: ls("runid") || null }).then(function (d) { if (!d || !d.km) throw "bad"; st.data = d; draw(w); })
        .catch(function () { w._s = null; if (w.firstChild) { w.textContent = ""; w.append(E("p", "bdn", "排行榜暫時讀不到，晚點再試。")); } });
    }, form ? 0 : 350);
  }
  function openForm(id) { if (LIVE) document.querySelectorAll('[data-board="' + id + '"]').forEach(function (w) { mount(w, true); }); }
  function draw(w) {
    var st = w._s, d = st.data; if (!d) return;
    w.textContent = ""; w.classList.add("on");
    var h = E("div", "bdh"); h.append(E("h3", "", st.spot ? "排行榜" : "全台總公里榜"), E("small", "", "跑者自填")); w.append(h);
    var top = E("div"); w.append(top);
    if (st.spot) {
      var t = E("div", "bdt"); t.setAttribute("role", "group"); t.setAttribute("aria-label", "排行方式");
      [["km", "總公里"], ["pace", "最快配速"]].forEach(function (x) { var b = B("", x[1], function () { st.tab = x[0]; draw(w); w.querySelector("[aria-pressed=true]").focus(); }); b.setAttribute("aria-pressed", st.tab === x[0]); t.append(b); });
      w.append(t);
    }
    var pace = st.tab === "pace", rows = pace ? d.pace : d.km, me = d.me;
    if (!rows.length) w.append(E("p", "bdn", pace && d.n ? "單次 3 公里以上才列入配速榜，還沒有人。" : st.spot ? "還沒有人，第一名等你。" : "還沒有人填。挑一個跑點，跑完來填第一筆。"));
    else {
      var ol = E("ol", "bdl"), li = function (r, n, v, mine) { var l = E("li", mine ? "me" : ""); var b = E("b", "", r), a = E("span", "", n), c = E("em", "", pace ? pc(v) : kmf(v)); c.append(E("small", "", pace ? "/km" : "km")); if (mine) a.append(E("i", "", "你")); l.append(b, a, c); ol.append(l); };
      rows.forEach(function (x) { li(x.r, x.n, x.v, x.me); });
      if (me && !rows.some(function (x) { return x.me; }) && (pace ? me.p : me.km)) li(pace ? me.rp : me.rk, d.name, pace ? me.p : me.km, true);
      w.append(ol);
    }
    if (!st.spot) return;
    if (!st.form) {
      var f = E("div", "bda"); f.append(B("bdb", d.today ? "修改今天的成績" : "填今天的成績", function () { st.form = true; draw(w); w.querySelector("input").focus({ preventScroll: true }); }));
      if (d.today) f.append(B("bdx", "刪除今天的", function () { send("run_drop", { p_runner: runner(), p_spot: st.spot }, "今天的成績刪掉了"); }));
      top.append(f); return;
    }
    var fm = E("form", "bdf"); fm.noValidate = true;
    var inp = function (lab, at, cls) { var l = E("label", cls || ""), i = E("input"); Object.keys(at).forEach(function (k) { i.setAttribute(k, at[k]); }); l.append(E("span", "", lab), i); fm.append(l); return i; };
    var T = d.today || {}, km = inp("公里", { inputmode: "decimal", autocomplete: "off", maxlength: 6, placeholder: "5.2" }), mi = inp("配速 分", { inputmode: "numeric", autocomplete: "off", maxlength: 2, placeholder: "6" }), se = inp("秒", { inputmode: "numeric", autocomplete: "off", maxlength: 2, placeholder: "30" }), nm = inp("暱稱（會公開）", { autocomplete: "nickname", maxlength: 10, placeholder: "別用本名也可以" }, "w");
    if (T.km) { km.value = +T.km; mi.value = Math.floor(T.p / 60); se.value = ("0" + T.p % 60).slice(-2); } nm.value = d.name || ls("runname") || "";
    var er = E("p", "bde"); er.setAttribute("role", "alert"); var go = E("button", "bdb", "送出"); go.type = "submit";
    var bx = E("div", "bda"); bx.append(go, B("bdx", "先不填", function () { st.form = false; draw(w); })); fm.append(er, bx, E("p", "bdn", "自由心證，同一個跑點一天一筆，再填會蓋掉。榜上只有暱稱和成績，不顯示日期。"));
    var num = function (v) { v = v.trim().replace(/[０-９．]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 65248); }); return /^\d+(\.\d*)?$|^\.\d+$/.test(v) ? +v : NaN; };
    var bad = function (i, k) { er.textContent = ERR[k]; i.setAttribute("aria-invalid", "true"); i.focus(); };
    fm.onsubmit = function (e) {
      e.preventDefault(); if (go.disabled) return; er.textContent = ""; [km, mi, se, nm].forEach(function (i) { i.removeAttribute("aria-invalid"); });
      var K = num(km.value), M = num(mi.value), S = se.value.trim() ? num(se.value) : 0, P = M * 60 + S, N = nm.value.trim();
      if (!(K >= .4 && K <= 100)) return bad(km, "km"); if (!(M % 1 === 0 && S % 1 === 0 && S < 60 && P >= 150 && P <= 900)) return bad(mi, "pace"); if (!N) return bad(nm, "name");
      var id = runner(); if (!id) { er.textContent = "這個瀏覽器不讓網頁存資料，沒辦法記成績"; return; }
      go.disabled = true; go.textContent = "送出中"; ls("runname", N);
      send("run_post", { p_runner: id, p_spot: st.spot, p_km: Math.round(K * 100) / 100, p_pace: P, p_name: N }, "", function (m) { go.disabled = false; go.textContent = "送出"; er.textContent = m; });
    };
    fm.oninput = function (e) { er.textContent = ""; e.target.removeAttribute("aria-invalid"); };
    top.append(fm);
    function send(fn, body, ok, fail) {
      call(fn, body).then(function (r) {
        if (r && r.error) { (fail || toast)(ERR[r.error] || "沒有送出，再試一次"); return; }
        st.data = r; st.form = false; if (fn === "run_post") { var s = load(); if (!(s[st.spot] && s[st.spot].d)) { s[st.spot] = { d: today() }; save(s); } track("run_score"); }
        draw(w); toast(ok || "記下來了，你在這裡總公里第 " + r.me.rk + " 名");
        document.querySelectorAll('[data-board="all"]').forEach(function (a) { a._s = null; mount(a); });
      }).catch(function () { (fail || toast)("沒有送出，檢查網路再試一次"); });
    }
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-log] button"); if (b) act(b.parentNode.dataset.log, b.dataset.a);
  });
  window.addEventListener("pagehide", function () { if (Object.keys(queue()).length) sync(); });
  window.addEventListener("storage", function (e) { if (e.key === KEY) fire(); });

  window.RunLog = {
    runner: runner, adopt: function (r) { if (UUID.test(r || "") && !count()) ls("runid", r); }, get: load, act: act, count: count, paint: paint, toast: toast, short: short, today: today, track: track,
    on: function (f) { subs.push(f); }, name: function () { return ls("runname"); },
    dropAll: function () { return call("run_drop", { p_runner: ls("runid"), p_spot: null }).then(function (r) { if (!r || r.error) throw "bad"; try { localStorage.removeItem("runname"); } catch (e) {} document.querySelectorAll("[data-board]").forEach(function (a) { if (a._s) { a._s = null; mount(a); } }); }); },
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
