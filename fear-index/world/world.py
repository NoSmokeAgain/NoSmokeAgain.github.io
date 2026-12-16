"""全球市場收盤日報（給台灣讀者）：台股收盤後，台北 16:00 統一結算。
用法：python3 fear-index/world/world.py [發文日 YYYY-MM-DD（台北），預設今天] [--mock] [--closed]
台日韓中：發文日 P 當天（各交易所當地日期）的收盤對前一交易日漲跌；P 沒開盤就標「休市」。
美股（S&P 500、那斯達克）：P 的前一個平日（美東日期）收盤，也就是台灣這天早上剛收的那一盤。
比特幣：截至台北 P 16:00（UTC 08:00）的 24 小時漲跌（Coinbase 1 小時 K）。
輸出 fear-index/world/<P>.json（text、cards、image_urls、topic_tag）與 <P>-1.png；已存在就跳過。
任何一個市場抓不到資料就整份不產生（exit 1），交給下一次排程重試；六個股市都休市也不產生。
"""
import json, sys, time, pathlib, datetime, urllib.request, urllib.parse

ROOT = pathlib.Path(__file__).parent
TPE = datetime.timezone(datetime.timedelta(hours=8))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
MOCK = '--mock' in sys.argv
P = datetime.date.fromisoformat(args[0]) if args else datetime.datetime.now(TPE).date()
R_US = P - datetime.timedelta(days=1)
while R_US.weekday() >= 5:
    R_US -= datetime.timedelta(days=1)
T = datetime.datetime(P.year, P.month, P.day, 16, tzinfo=TPE)  # 結算時間：台北 16:00 = UTC 08:00
OUT_J, OUT_P = ROOT / f'{P}.json', ROOT / f'{P}-1.png'
if OUT_J.exists() and not MOCK:
    print(OUT_J.name, 'exists, skip'); sys.exit(0)
if not MOCK and datetime.datetime.now(TPE) < T:
    sys.exit(f'too early: settlement is {T.isoformat()}')

MARKETS = [  # (地區, 指數名, Yahoo 代號, 代碼, 交易日)
    ('台灣', '加權指數', '^TWII', 'TW', P),
    ('日本', '日經 225', '^N225', 'JP', P),
    ('韓國', 'KOSPI', '^KS11', 'KR', P),
    ('中國', '滬深 300', '000300.SS', 'CN', P),
    ('美國', 'S&P 500', '^GSPC', 'US', R_US),
    ('美國', '那斯達克', '^IXIC', 'US', R_US),
    ('美國', '費城半導體', '^SOX', 'US', R_US),
]
# 美元兌台幣：台北今天 16:00；黃金、美債、原油（WTI）：美東前一交易日收盤（抓不到只顯示 —，不擋發文）
MACRO = [('美元/台幣', 'TWD=X', 'USDTWD'), ('黃金', 'GC=F', 'GOLD'), ('美債 10 年', '^TNX', 'UST10'), ('原油', 'CL=F', 'WTI')]
RED, GREEN, GREY = '#ff5a4e', '#3ecf8e', '#6b7078'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
WK = '一二三四五六日'


def get(url, tries=4):
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            err = e
            if i + 1 < tries:
                time.sleep(5 * (i + 1))
    raise RuntimeError(f'{url}: {err}')


def yahoo_bars(sym, tries=4):
    """回傳 [(當地日期, 收盤)]，已排除還在交易中的當天 K 棒。"""
    q = urllib.parse.quote(sym)
    try:
        j = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=1mo&interval=1d', tries)
    except RuntimeError:
        j = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{q}?range=1mo&interval=1d', tries)
    res = j['chart']['result'][0]
    off = res['meta']['gmtoffset']
    tz = datetime.timezone(datetime.timedelta(seconds=off))
    bars = {}
    for t, c in zip(res.get('timestamp') or [], res['indicators']['quote'][0]['close']):
        if c is not None:
            bars[datetime.datetime.fromtimestamp(t, tz).date()] = c
    out = sorted(bars.items())
    now = time.time()
    today = datetime.datetime.fromtimestamp(now, tz).date()
    reg_end = (res['meta'].get('currentTradingPeriod') or {}).get('regular', {}).get('end', 0)
    if out and out[-1][0] == today and now < reg_end:
        out.pop()
    return out


def yf_bars(sym):
    """用 yfinance（會處理 Yahoo 的 cookie／crumb，GitHub 主機直接打 API 常被 429）。日期為交易所當地日期。"""
    import yfinance as yf
    err = None
    for i in range(4):
        try:
            h = yf.Ticker(sym).history(period='1mo', interval='1d', auto_adjust=False)
            if len(h):
                return sorted({ts.date(): float(c) for ts, c in h['Close'].items() if c == c}.items())
            err = 'empty'
        except Exception as e:
            err = e
        time.sleep(5 * (i + 1))
    raise RuntimeError(f'yfinance {sym}: {err}')


def eastmoney_bars(secid, tries=4):
    """東方財富日 K（滬深 300：1.000300），Yahoo 的 000300.SS 常缺資料。"""
    j = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&klt=101&fqt=0&lmt=30'
            '&fields1=f1,f2,f3&fields2=f51,f53', tries)
    return sorted((datetime.date.fromisoformat(k.split(',')[0]), float(k.split(',')[1])) for k in (j.get('data') or {}).get('klines') or [])


def tencent_bars(code, tries=4):
    j = get(f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,30,', tries)
    d = j['data'][code]
    return sorted((datetime.date.fromisoformat(k[0]), float(k[2])) for k in (d.get('day') or d.get('qfqday') or []))


def sina_bars(code):
    j = get(f'https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData?symbol={code}&scale=240&ma=no&datalen=30')
    return sorted((datetime.date.fromisoformat(k['day'][:10]), float(k['close'])) for k in j or [])


# Yahoo 的 000300.SS 歷史資料常缺，滬深 300 先用騰訊、新浪、東方財富
ALT = {'000300.SS': [lambda: tencent_bars('sh000300'), lambda: sina_bars('sh000300'), lambda: eastmoney_bars('1.000300')]}


# 美股休市日（NYSE）；不是休市日卻沒有 K 棒＝資料來源漏資料，不能標「休市」
US_HOLIDAYS = {datetime.date.fromisoformat(x) for x in (
    '2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25 '
    '2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24').split()}
STOOQ = {'^GSPC': '^spx', '^IXIC': '^ndq', '^SOX': '^sox', '^N225': '^nkx', '^KS11': '^kospi'}
EM = {'^GSPC': '100.SPX', '^IXIC': '100.IXIC', '^SOX': '100.SOX', '^N225': '100.N225', '^KS11': '100.KS11'}
TC = {'^GSPC': 'usINX', '^IXIC': 'usIXIC', '^SOX': 'usSOX'}


def stooq_bars(code):
    import csv, io
    url = f'https://stooq.com/q/d/l/?s={urllib.parse.quote(code)}&i=d'
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        rows = list(csv.DictReader(io.StringIO(r.read().decode())))
    return sorted((datetime.date.fromisoformat(x['Date']), float(x['Close'])) for x in rows[-40:] if x.get('Close') not in (None, '', 'N/D'))


def twse_bars():
    """加權指數用證交所資料（wave/data/wave.json，每日收盤後由 update-wave.yml 更新），Yahoo 偶爾會漏掉整天。"""
    p = ROOT.parent.parent / 'wave' / 'data' / 'wave.json'
    d = json.loads(p.read_text())
    s = next(x for x in d['series'] if x['code'] == 'TAIEX')
    return [(datetime.date.fromisoformat(b[0]), float(b[4])) for b in s['bars'][-40:] if b[4] > 0]


def quote_fix(sym, R, bars):
    """K 棒缺漏時，用 Yahoo 報價欄位（最新收盤＋官方前一日收盤）補當天漲跌；只在 R 就是最新交易日時可用。"""
    try:
        import yfinance as yf
        fi = yf.Ticker(sym).fast_info
        last, prev = float(fi['last_price']), float(fi['previous_close'])
    except Exception as e:
        print(sym, 'quote fallback failed:', e); return None
    have = dict(bars)
    if R in have and abs(have[R] / last - 1) > 0.002:   # 最新價不是 R 當天的收盤 → 不用
        print(sym, 'quote last', last, 'does not match', R, have[R]); return None
    if R not in have and any(d > R for d in have):
        return None
    if not prev or abs(last / prev - 1) > 0.15:
        return None
    print(sym, 'quote fallback: last', last, 'prev', prev)
    sp = [c for d, c in bars if d < R][-4:]
    return {'close': last, 'prev': prev, 'chg': (last / prev - 1) * 100, 'spark': sp + [prev, last]}


def stock(sym, R):
    """多個來源合併（同一天以排前面的為準），補上單一來源漏掉的交易日。"""
    srcs = list(ALT.get(sym, []))
    if sym == '^TWII':
        srcs.append(twse_bars)
    srcs += [lambda: yf_bars(sym), lambda: yahoo_bars(sym, 1)]  # 備援來源只試一次，避免 429 重試拖慢整體
    if sym in EM:
        srcs.append(lambda: eastmoney_bars(EM[sym], 1))
    if sym in TC:
        srcs.append(lambda: tencent_bars(TC[sym], 1))
    if sym in STOOQ:
        srcs.append(lambda: stooq_bars(STOOQ[sym]))
    merged = {}
    for i, f in enumerate(srcs):
        try:
            b = f()
        except Exception as e:
            print(sym, 'source', i, 'failed:', e); continue
        print(sym, 'source', i, [(d.isoformat(), round(c, 2)) for d, c in b[-3:]])
        common = [d for d, _ in b if d in merged]
        if common and any(abs(dict(b)[d] / merged[d] - 1) > 0.01 for d in common):
            print(sym, 'source', i, 'disagrees with earlier sources, ignored'); continue
        for d, c in b:
            merged.setdefault(d, c)
        if R in merged and any(d < R for d in merged):
            # 有當天，也有前一根：確認前一根就是前一個平日（或中間只隔假日）就夠了
            prev = max(d for d in merged if d < R)
            gap = [prev + datetime.timedelta(days=k) for k in range(1, (R - prev).days)]
            if not [g for g in gap if g.weekday() < 5]:
                break
    bars = sorted(merged.items())
    print(sym, [(d.isoformat(), round(c, 2)) for d, c in bars[-4:]])
    # 一週內完全沒有 K 棒＝資料來源有問題，不是休市
    if not any(R - datetime.timedelta(days=7) <= d <= R for d, _ in bars):
        raise RuntimeError(f'{sym}: no recent bars')
    US = sym in ('^GSPC', '^IXIC', '^SOX')
    for i, (d, c) in enumerate(bars):
        if d == R and i > 0:
            pd_, pv = bars[i - 1]
            # 前一根和今天之間隔了平日：台股用證交所資料不會漏、美股看休市表，其他市場無法確認是否為當地假日 → 不算漲跌
            gap = [pd_ + datetime.timedelta(days=k) for k in range(1, (R - pd_).days)]
            miss = [g for g in gap if g.weekday() < 5 and not (US and g in US_HOLIDAYS)]
            if miss and sym != '^TWII':
                print(sym, 'missing bars on', [g.isoformat() for g in miss])
                q = quote_fix(sym, R, bars)
                return q or {'closed': True, 'na': True, 'last': pd_.isoformat()}
            return {'close': c, 'prev': pv, 'chg': (c / pv - 1) * 100, 'spark': [x for _, x in bars[max(0, i - 5):i + 1]]}
    if US and R.weekday() < 5 and R not in US_HOLIDAYS:
        print(sym, R, 'is a trading day but no bar')
        q = quote_fix(sym, R, bars)
        last = [b for b in bars if b[0] < R]
        return q or {'closed': True, 'na': True, 'last': last[-1][0].isoformat() if last else None}
    last = [b for b in bars if b[0] < R]
    return {'closed': True, 'last': last[-1][0].isoformat() if last else None}

def macro(sym):
    ref = P if sym == 'TWD=X' else R_US
    try:
        bars = yf_bars(sym)
    except Exception as e:
        print('macro failed', sym, e); return None
    bars = [(d, c) for d, c in bars if d <= ref]
    if len(bars) < 2 or bars[-1][0] < ref - datetime.timedelta(days=4):
        print('macro stale', sym, bars[-2:]); return None
    (d0, pv), (d1, c) = bars[-2], bars[-1]
    if sym == '^TNX' and c > 20:  # 舊格式是殖利率 ×10
        c, pv = c / 10, pv / 10
    print(sym, d1, round(c, 3))
    return {'close': c, 'prev': pv, 'chg': (c / pv - 1) * 100, 'bp': (c - pv) * 100 if sym == '^TNX' else None,
            'date': d1.isoformat(), 'spark': [x for _, x in bars[-6:]]}


def btc():
    """截至 T 的 24 小時漲跌；走勢線為前 5 天每天同一時間的價格。"""
    end = T.astimezone(datetime.timezone.utc)
    st = end - datetime.timedelta(days=5)
    ts = lambda d: d.strftime('%Y-%m-%dT%H:%M:%SZ')
    try:  # Coinbase 1 小時 K：[time, low, high, open, close, volume]，time 為該小時開始（UTC）
        rows = sorted(get(f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start={ts(st)}&end={ts(end)}'))
        rows = [r for r in rows if r[0] + 3600 <= end.timestamp()]
        opens = {r[0]: r[3] for r in rows}
        marks = [int((end - datetime.timedelta(days=k)).timestamp()) for k in range(5, 0, -1)]
        if rows and rows[-1][0] + 3600 == int(end.timestamp()) and all(m in opens for m in marks):
            cl, pv = rows[-1][4], opens[marks[-1]]
            return {'close': cl, 'prev': pv, 'chg': (cl / pv - 1) * 100, 'spark': [opens[m] for m in marks] + [cl]}
        raise RuntimeError('coinbase: incomplete hourly candles')
    except Exception as ex:  # 備援：yfinance BTC-USD 1 小時 K
        print('coinbase failed, fallback to yfinance:', ex)
        import yfinance as yf
        h = yf.Ticker('BTC-USD').history(period='7d', interval='1h')
        px = {int(t.timestamp()): (float(o), float(c)) for t, o, c in zip(h.index, h['Open'], h['Close'])}
        e = int(end.timestamp())
        marks = [e - 86400 * k for k in range(5, 0, -1)]
        if e - 3600 in px and all(m in px for m in marks):
            cl, pv = px[e - 3600][1], px[marks[-1]][0]
            return {'close': cl, 'prev': pv, 'chg': (cl / pv - 1) * 100, 'spark': [px[m][0] for m in marks] + [cl]}
        raise RuntimeError('yfinance BTC-USD: incomplete hourly candles')


def tw_sectors():
    """證交所類股指數當天漲跌幅 {類股: %}；抓不到就回傳 {}（重點句略過，不擋發文）。"""
    ymd = P.strftime('%Y%m%d')
    for t in ('IND', 'ALLBUT0999'):
        try:
            j = get(f'https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={ymd}&type={t}&response=json')
        except Exception as e:
            print('twse sectors failed', t, e); continue
        out = {}
        for tb in j.get('tables') or []:
            f = tb.get('fields') or []
            if '指數' not in f or '漲跌百分比(%)' not in f:
                continue
            ni, pi, si = f.index('指數'), f.index('漲跌百分比(%)'), f.index('漲跌(+/-)') if '漲跌(+/-)' in f else None
            for r in tb.get('data') or []:
                n = r[ni]
                if not n.endswith('類指數') or '未含' in n or '報酬' in n:
                    continue
                try:
                    v = abs(float(str(r[pi]).replace(',', '')))
                except ValueError:
                    continue
                neg = '-' in str(r[pi]) or (si is not None and '-' in str(r[si]) and '+' not in str(r[si]))
                k = n[:-3]
                if k in ('水泥窯製', '塑膠化工', '機電', '化學生技醫療'):  # 跨類合併指數，避免和子類股重複
                    continue
                out['電子' if k == '電子工業' else k] = -v if neg else v
        if out:
            return out
    return {}


if MOCK:  # 12/11 真實收盤，走勢線為示意
    def mk(cl, pv, sp): return {'close': cl, 'prev': pv, 'chg': (cl / pv - 1) * 100, 'spark': sp + [pv, cl]}
    data = [mk(36814.39, 38880.12, [38100, 38400, 38633.29]), mk(57564.61, 59814.04, [58600, 59000, 59354.99]),
            mk(5064.32, 5351.09, [5150, 5210, 5260.88]), mk(3989.75, 4016.95, [3970, 3985, 3995.85]),
            mk(7066.17, 7046.57, [7190, 7230, 7257.08, 7258.07]), mk(23587.96, 23334.34, [23800, 23950, 24026.11, 24063.38])]
    data.append(mk(7012.4, 7150.2, [7300, 7250, 7200, 7180]))
    macros = [dict(mk(32.415, 32.376, [32.2, 32.3, 32.35]), bp=None), dict(mk(4210.5, 4180.2, [4150, 4170, 4190]), bp=None),
              dict(mk(4.252, 4.221, [4.18, 4.2, 4.21]), bp=3.1),
              dict(mk(58.42, 59.31, [60.1, 59.8, 59.5]), bp=None)]
    if '--closed' in sys.argv:
        data[3] = {'closed': True, 'last': '2026-12-10'}
    b = mk(46934.52, 46882.9, [45200, 46100, 47300, 46500])
    sectors = {'電子': -5.62, '半導體': -5.9, '金融保險': -3.21, '航運': -7.12, '生技醫療': -1.1, '塑膠': -4.0}
else:
    data = [stock(m[2], m[4]) for m in MARKETS]
    macros = [macro(m[1]) for m in MACRO]
    b = btc()
    sectors = {} if data[0].get('closed') else tw_sectors()
    print('sectors', sectors)

if all(d.get('closed') for d in data):
    print('all stock markets closed for', P, '- no post'); sys.exit(0)

pc = lambda v: f'{"+" if v > 0 else ""}{v:.2f}%'
md = lambda d: f'{d.month}/{d.day}'
items = []
for (region, name, sym, code, rd), d in zip(MARKETS, data):
    note = f'{md(rd)} 週{WK[rd.weekday()]}' if rd != P else ''
    items.append(dict(d, region=region, name=name, code=code, badge='SOX' if sym == '^SOX' else code, note=note,
                      last=md(datetime.date.fromisoformat(d['last'])) if d.get('last') else ''))
crypto = dict(b, region='比特幣', name='BTC / USD', code='BTC')
macro_items = [dict(m or {}, name=n, code=c, missing=m is None) for (n, _, c), m in zip(MACRO, macros)]
open_ = [x for x in items if not x.get('closed')]
up, down = sum(x['chg'] > 0 for x in open_), sum(x['chg'] < 0 for x in open_)
best, worst = max(open_, key=lambda x: x['chg']), min(open_, key=lambda x: x['chg'])
nm = lambda x: x['name'] if x['region'] == '美國' else f"{x['region']} {x['name']}"
card = {'date': f'{P:%Y.%m.%d}', 'wk': '週' + WK[P.weekday()], 'items': items, 'crypto': crypto,
        'us_date': f'{md(R_US)} 週{WK[R_US.weekday()]}', 'macro': macro_items,
        'breadth': {'up': up, 'down': down, 'closed': sum(1 for x in items if x.get('closed') and not x.get('na'))},
        'best': {'name': nm(best), 'chg': best['chg']}, 'worst': {'name': nm(worst), 'chg': worst['chg']}}

fmt = lambda d: '資料缺漏' if d.get('na') else '休市' if d.get('closed') else pc(d['chg'])
# 重點句：只用數字判斷，不加主觀看法
SHORT = {'TW': '台股', 'JP': '日股', 'KR': '韓股', 'CN': '陸股'}
asia = [x for x in items if x['code'] != 'US' and not x.get('closed')]
us = [x for x in items if x['code'] == 'US' and x['name'] != '費城半導體' and not x.get('closed')]


def over(vals):  # 共同超過的門檻（5% 或 3%）
    m = min(abs(v) for v in vals)
    return next((t for t in (10, 5, 3) if m > t), None)


parts = []
asia_na = any(x.get('na') for x in items if x['code'] != 'US')
if len(asia) >= 2 and asia_na:  # 有市場資料缺漏時不說「全面」
    ups = [SHORT[x['code']] for x in asia if x['chg'] > 0]
    dns = [SHORT[x['code']] for x in asia if x['chg'] < 0]
    parts.append('，'.join(p for p in ('、'.join(ups) + '上漲' if ups else '', '、'.join(dns) + '下跌' if dns else '') if p))
elif len(asia) >= 2:
    if all(x['chg'] > 0 for x in asia):
        parts.append('亞股全面上漲')
    elif all(x['chg'] < 0 for x in asia):
        parts.append('亞股全面下跌')
    else:
        parts.append('亞股漲跌互見')
    for sign, word in ((1, '漲'), (-1, '跌')):
        for lo, hi in ((10, 1e9), (5, 10), (3, 5)):
            g = [x for x in asia if lo < x['chg'] * sign <= hi]
            if g:
                parts.append('、'.join(SHORT[x['code']] for x in g) + f'{word}逾 {lo}%')
if us:
    when = '美股前一晚' if (P - R_US).days == 1 else f'美股上週{WK[R_US.weekday()]}' if P.weekday() == 0 else f'美股 {md(R_US)}'
    if len(us) == 2 and us[0]['chg'] * us[1]['chg'] < 0:
        parts.append(when + '漲跌互見')
    else:
        a = sum(x['chg'] for x in us) / len(us)
        parts.append(when + ('平盤' if abs(a) < 0.05 else ('小漲' if a > 0 else '小跌') if abs(a) < 0.5 else ('大漲' if a > 0 else '大跌') if abs(a) >= 1.5 else ('上漲' if a > 0 else '下跌')))
hl = ['，'.join(parts) + '。'] if parts else []
tw = next((x for x in asia if x['code'] == 'TW'), None)
if tw and len(sectors) >= 5:  # 類股：依大盤方向講最重／最強，再補一個相對抗跌或相對弱勢
    lo, hi = min(sectors, key=sectors.get), max(sectors, key=sectors.get)
    f1 = lambda n: f'{n}股{"漲" if sectors[n] > 0 else "跌"}幅 {abs(sectors[n]):.1f}%'
    ext, opp = (lo, hi) if tw['chg'] < 0 else (hi, lo)
    mid = f'，{f1("電子")}' if '電子' in sectors and '電子' not in (ext, opp) else ''  # 電子股是台股權重最大的類股，固定帶到
    if tw['chg'] < 0:
        hl_sec = f'類股以{f1(ext)} 最重{mid}，{f1(opp)} ' + ('逆勢上漲' if sectors[opp] > 0 else '相對抗跌') + '。'
    else:
        hl_sec = f'類股以{f1(ext)} 最強{mid}，{f1(opp)} ' + ('逆勢下跌' if sectors[opp] < 0 else '相對落後') + '。'
else:
    hl_sec = ''
if tw and len(asia) >= 3:
    if tw['chg'] == max(x['chg'] for x in asia):
        hl.append('台股今天在亞洲最強。')
    elif tw['chg'] == min(x['chg'] for x in asia):
        hl.append('台股今天在亞洲最弱。')
if hl_sec:
    hl.insert(1, hl_sec)
if abs(b['chg']) > 3:
    hl.append(f"比特幣 24 小時{'漲' if b['chg'] > 0 else '跌'}逾 {over([b['chg']])}%。")

lines = [f'全球市場收盤（{md(P)} 週{WK[P.weekday()]}）', *hl, '',
         f'台灣 加權指數 {fmt(data[0])}',
         f'日本 日經 225 {fmt(data[1])}',
         f'韓國 KOSPI {fmt(data[2])}',
         f'中國 滬深 300 {fmt(data[3])}',
         f'美國（{md(R_US)} 週{WK[R_US.weekday()]}）S&P 500 {fmt(data[4])}、那斯達克 {fmt(data[5])}、費半 {fmt(data[6])}',
         '、'.join(f"{x['name']} {x['close']:.2f}%（{'+' if x['bp'] >= 0 else '−'}{abs(x['bp']):.0f}bp）" if x.get('bp') is not None
                   else f"{x['name']} {x['close']:.3f}（{pc(x['chg'])}）" if x['code'] == 'USDTWD'
                   else f"{x['name']} {pc(x['chg'])}" for x in macro_items if not x['missing']),
         f'比特幣 {pc(b["chg"])}',
         '',
         '台北時間（UTC+8）16:00 結算：亞股、美元/台幣為今天收盤，美股、黃金、美債、原油為前一交易日收盤，比特幣為截至 16:00 的 24 小時漲跌。',
         '統計觀察，非投資建議。']
j = {'slot': 'world', 'report_date': P.isoformat(), 'us_date': R_US.isoformat(), 'cards': [card], 'topic_tag': '股市', 'text': '\n'.join(lines),
     'image_urls': [f'https://happydog.tw/fear-index/world/{P}-1.png']}

if MOCK:
    OUT_J, OUT_P = ROOT / 'mock.json', ROOT / 'mock.png'

# 先出圖再寫 JSON：JSON 出現代表圖也好了
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    kw = {}
    for exe in ('/usr/bin/google-chrome', '/usr/bin/chromium'):  # GitHub 主機內建 Chrome，不必另外下載 Playwright 的 chromium
        if pathlib.Path(exe).exists():
            kw['executable_path'] = exe; break
    br = p.chromium.launch(**kw)
    pg = br.new_page(viewport={'width': 1080, 'height': 1350})
    pg.add_init_script('window.D=' + json.dumps(card, ensure_ascii=False))
    pg.goto((ROOT / 'world.html').resolve().as_uri())
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT_P))
    br.close()
OUT_J.write_text(json.dumps(j, ensure_ascii=False, indent=1))
print(OUT_J.name, OUT_P.name)
print(j['text'])
