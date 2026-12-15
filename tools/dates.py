"""日期區間補年份。週榜 data 的 range 只寫「12/8–12/15」，年份由 date（更新日）推算；跨年寫成 2026/12/29–2027/1/4。"""
import re


def with_year(rng, date):
    a, b = re.split(r"\s*[–—-]\s*", rng.strip(), maxsplit=1)
    if a.count("/") == 2:
        return rng  # 已經有年份
    y, m = int(date[:4]), int(date[5:7])
    ma, mb = int(a.split("/")[0]), int(b.split("/")[0])
    end = y - 1 if mb > m else y
    start = end - 1 if ma > mb else end
    return f"{end}/{a}–{b}" if start == end else f"{start}/{a}–{end}/{b}"
