"""全球市場收盤日報：美（S&P 500、那斯達克）台日韓中股市＋比特幣，台北 08:00 統一結算。
用法：python3 fear-index/world/world.py [發文日 YYYY-MM-DD（台北），預設今天] [--mock]
報告日 R = 發文日的前一個平日。股市取 R 當天（各交易所當地日期）的收盤對前一交易日漲跌，R 沒開盤就標「休市」；
比特幣取 UTC 日期 R 的日 K（台北 R 08:00 → 隔天 08:00）漲跌。
輸出 fear-index/world/<發文日>.json（text、cards、image_urls、topic_tag）與 <發文日>-1.png；已存在就跳過。
任何一個市場抓不到資料就整份不產生（exit 1），交給下一次排程重試；六個股市都休市也不產生。
"""
import json, sys, time, pathlib, datetime, urllib.request, urllib.parse

ROOT = pathlib.Path(__file__).parent
TPE = datetime.timezone(datetime.timedelta(hours=8))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
MOCK = '--mock' in sys.argv
P = datetime.date.fromisoformat(args[0]) if args else datetime.datetime.now(TPE).date()
R = P - datetime.timedelta(days=1)
while R.weekday() >= 5:
    R -= datetime.timedelta(days=1)
OUT_J, OUT_P = ROOT / f'{P}.json', ROOT / f'{P}-1.png'
if OUT_J.exists() and not MOCK:
    print(OUT_J.name, 'exists, skip'); sys.exit(0)

MARKETS = [  # (地區, 指數名, Yahoo 代號)
    ('美國', 'S&P 500', '^GSPC'),
    ('美國', '那斯達克', '^IXIC'),
    ('台灣', '加權指數', '^TWII'),
    ('日本', '日經 225', '^N225'),
    ('韓國', 'KOSPI', '^KS11'),
    ('中國', '滬深 300', '000300.SS'),
]
RED, GREEN, GREY = '#ff5a4e', '#3ecf8e', '#6b7078'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
WK = '一二三四五六日'


def get(url):
    err = None
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    raise RuntimeError(f'{url}: {err}')


def yahoo_bars(sym):
    """回傳 [(當地日期, 收盤)]，已排除還在交易中的當天 K 棒。"""
    q = urllib.parse.quote(sym)
    try:
        j = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=1mo&interval=1d')
    except RuntimeError:
        j = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{q}?range=1mo&interval=1d')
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


def eastmoney_bars(secid):
    """東方財富日 K（滬深 300：1.000300），Yahoo 的 000300.SS 常缺資料。"""
    j = get(f'https://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&klt=101&fqt=0&lmt=30'
            '&fields1=f1,f2,f3&fields2=f51,f53')
    return sorted((datetime.date.fromisoformat(k.split(',')[0]), float(k.split(',')[1])) for k in (j.get('data') or {}).get('klines') or [])


def tencent_bars(code):
    j = get(f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,30,')
    d = j['data'][code]
    return sorted((datetime.date.fromisoformat(k[0]), float(k[2])) for k in (d.get('day') or d.get('qfqday') or []))


def sina_bars(code):
    j = get(f'https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData?symbol={code}&scale=240&ma=no&datalen=30')
    return sorted((datetime.date.fromisoformat(k['day'][:10]), float(k['close'])) for k in j or [])


# Yahoo 的 000300.SS 歷史資料常缺，滬深 300 先用騰訊、新浪、東方財富
ALT = {'000300.SS': [lambda: tencent_bars('sh000300'), lambda: sina_bars('sh000300'), lambda: eastmoney_bars('1.000300')]}


def stock(sym):
    bars = []
    for i, f in enumerate(ALT.get(sym, [])):
        try:
            bars = f()
        except Exception as e:
            print(sym, 'source', i, 'failed:', e); bars = []
        if any(d >= R - datetime.timedelta(days=7) for d, _ in bars):
            break
        print(sym, 'source', i, 'no recent bars:', bars[-2:])
    if not any(d >= R - datetime.timedelta(days=7) for d, _ in bars):
        try:
            bars = yf_bars(sym)
        except Exception as e:
            print('yfinance failed, fallback to raw yahoo:', e)
            bars = yahoo_bars(sym)
    print(sym, [(d.isoformat(), round(c, 2)) for d, c in bars[-4:]])
    # 一週內完全沒有 K 棒＝資料來源有問題，不是休市
    if not any(R - datetime.timedelta(days=7) <= d <= R for d, _ in bars):
        raise RuntimeError(f'{sym}: no recent bars')
    for i, (d, c) in enumerate(bars):
        if d == R and i > 0:
            pv = bars[i - 1][1]
            return {'close': c, 'prev': pv, 'chg': (c / pv - 1) * 100, 'spark': [x for _, x in bars[max(0, i - 5):i + 1]]}
    last = [b for b in bars if b[0] < R]
    return {'closed': True, 'last': last[-1][0].isoformat() if last else None}


def btc():
    start = datetime.datetime(R.year, R.month, R.day, tzinfo=datetime.timezone.utc)
    try:  # Coinbase 日 K：[time, low, high, open, close, volume]，time 為 UTC 00:00
        s = start.strftime('%Y-%m-%dT%H:%M:%SZ')
        s = (start - datetime.timedelta(days=6)).strftime('%Y-%m-%dT%H:%M:%SZ')
        e = (start + datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
        rows = sorted(get(f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&start={s}&end={e}'))
        rows = [r for r in rows if r[0] <= int(start.timestamp())]
        for t, lo, hi, op, cl, v in rows:
            if t == int(start.timestamp()):
                return {'close': cl, 'prev': op, 'chg': (cl / op - 1) * 100, 'spark': [rows[0][3]] + [r[4] for r in rows][-6:]}
        raise RuntimeError('coinbase: no candle for ' + str(R))
    except Exception as ex:  # 備援：Yahoo BTC-USD（日 K 也以 UTC 切日）
        print('coinbase failed, fallback to yahoo:', ex)
        res = get('https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=1mo&interval=1d')['chart']['result'][0]
        bars = {datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date(): c
                for t, c in zip(res['timestamp'], res['indicators']['quote'][0]['close']) if c is not None}
        prev = R - datetime.timedelta(days=1)
        if R in bars and prev in bars:
            ks = sorted(k for k in bars if k <= R)[-6:]
            return {'close': bars[R], 'prev': bars[prev], 'chg': (bars[R] / bars[prev] - 1) * 100, 'spark': [bars[k] for k in ks]}
        raise RuntimeError('yahoo BTC-USD: no bar for ' + str(R))


if MOCK:  # 12/11 真實收盤，走勢線為示意
    def mk(cl, pv, sp): return {'close': cl, 'prev': pv, 'chg': (cl / pv - 1) * 100, 'spark': sp + [pv, cl]}
    data = [mk(7066.17, 7046.57, [7190, 7230, 7257.08, 7258.07]), mk(23587.96, 23334.34, [23800, 23950, 24026.11, 24063.38]),
            mk(36814.39, 38880.12, [38100, 38400, 38633.29]), mk(57564.61, 59814.04, [58600, 59000, 59354.99]),
            mk(5064.32, 5351.09, [5150, 5210, 5260.88]), mk(3989.75, 4016.95, [3970, 3985, 3995.85])]
    if '--closed' in sys.argv:
        data[5] = {'closed': True, 'last': '2026-12-10'}
    b = mk(46934.52, 46882.9, [45200, 46100, 47300, 46500])
else:
    data = [stock(m[2]) for m in MARKETS]
    b = btc()

if all(d.get('closed') for d in data):
    print('all stock markets closed on', R, '- no post'); sys.exit(0)

pc = lambda v: f'{"+" if v > 0 else ""}{v:.2f}%'
md = lambda d: f'{d.month}/{d.day}'
CODES = ['US', 'US', 'TW', 'JP', 'KR', 'CN']
items = []
for (region, name, sym), code, d in zip(MARKETS, CODES, data):
    items.append(dict(d, region=region, name=name, code=code, last=md(datetime.date.fromisoformat(d['last'])) if d.get('last') else ''))
crypto = dict(b, region='比特幣', name='BTC / USD', code='BTC')
open_ = [x for x in items if not x.get('closed')]
up, down = sum(x['chg'] > 0 for x in open_), sum(x['chg'] < 0 for x in open_)
best, worst = max(open_, key=lambda x: x['chg']), min(open_, key=lambda x: x['chg'])
card = {'date': f'{R:%Y.%m.%d}', 'wk': '週' + WK[R.weekday()], 'items': items, 'crypto': crypto,
        'breadth': {'up': up, 'down': down, 'closed': len(items) - len(open_)},
        'best': {'name': f"{best['region']} {best['name']}" if best['region'] != '美國' else best['name'], 'chg': best['chg']},
        'worst': {'name': f"{worst['region']} {worst['name']}" if worst['region'] != '美國' else worst['name'], 'chg': worst['chg']}}

fmt = lambda d: '休市' if d.get('closed') else pc(d['chg'])
lines = [f'全球市場收盤（{md(R)} 週{WK[R.weekday()]}）',
         f'美國 S&P 500 {fmt(data[0])}、那斯達克 {fmt(data[1])}',
         f'台灣 加權指數 {fmt(data[2])}',
         f'日本 日經 225 {fmt(data[3])}',
         f'韓國 KOSPI {fmt(data[4])}',
         f'中國 滬深 300 {fmt(data[5])}',
         f'比特幣 {pc(b["chg"])}',
         '',
         '台北時間（UTC+8）08:00 結算；股市為各市場當地交易日收盤，比特幣為截至台北 08:00（UTC 00:00）的 24 小時漲跌。',
         '統計觀察，非投資建議。']
j = {'slot': 'world', 'report_date': R.isoformat(), 'cards': [card], 'topic_tag': '股市', 'text': '\n'.join(lines),
     'image_urls': [f'https://happydog.tw/fear-index/world/{P}-1.png']}

if MOCK:
    OUT_J, OUT_P = ROOT / 'mock.json', ROOT / 'mock.png'

# 先出圖再寫 JSON：JSON 出現代表圖也好了
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={'width': 1080, 'height': 1350})
    pg.add_init_script('window.D=' + json.dumps(card, ensure_ascii=False))
    pg.goto((ROOT / 'world.html').resolve().as_uri())
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT_P))
    br.close()
OUT_J.write_text(json.dumps(j, ensure_ascii=False, indent=1))
print(OUT_J.name, OUT_P.name)
print(j['text'])
