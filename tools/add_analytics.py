"""在全站 HTML 的 <head> 後面插入 Google 代碼（GTM）。重複執行不會重複插入。
用法：python tools/add_analytics.py [檔案或資料夾...]（不帶參數＝整個網站）"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GTM = "GTM-W59FJ5XL"
TAG = f"""<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());dataLayer.push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id={GTM}"></script>
<!--/site:analytics-->"""
SKIP = {".git", "node_modules", "admin"}
BLOCK = re.compile(r"\n?<!--site:analytics-->.*?<!--/site:analytics-->", re.S)


def add(p: Path) -> bool:
    s = p.read_text(encoding="utf-8", errors="ignore")
    t = BLOCK.sub("", s)
    t, n = re.subn(r"(<head[^>]*>)", lambda m: m.group(1) + "\n" + TAG, t, count=1, flags=re.I)
    if n and t != s:
        p.write_text(t, encoding="utf-8")
        return True
    return False


def files(args):
    targets = [Path(a).resolve() for a in args] or [ROOT]
    for t in targets:
        if t.is_file():
            yield t
        else:
            for p in t.rglob("*.html"):
                if not SKIP & set(p.relative_to(ROOT).parts):
                    yield p


if __name__ == "__main__":
    n = sum(add(p) for p in files(sys.argv[1:]))
    print("analytics 已更新", n, "個檔案")
