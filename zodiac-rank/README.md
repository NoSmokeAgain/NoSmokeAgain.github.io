# 脆友星座週榜
每週一個 `data/<年>-w<ISO週>.json`，跑 `python3 zodiac-rank/scripts/build.py`，再跑 `python3 tools/build_site.py --home`。同一週重跑覆蓋同一頁，網址固定 https://happydog.tw/zodiac-rank/<week>/ 。
產生：總覽頁、每週頁（card.png 討論度、card2.png 好評 vs 壞評、og.png）、sitemap、首頁縮圖。
- 欄位：week、date（更新日）、published（首次發布日，同週重跑沿用）、range（「M/D–M/D」，不寫年份）、posts 有效篇數、found 抓到篇數、npos／nneg 好評／壞評篇數、summary 導言 1–2 句。
- rows 固定 12 筆，依 n 由大到小：k 星座（不加「座」）、posts、n 討論度、pos／neg 好評／壞評讚數、note 網頁用 1–2 句，只寫貼文裡真的有的。
- good／bad 各 3 筆，依 pos／neg 由大到小：k、q 原文節錄（一字不差，24 字內；全形直線「｜」＝圖卡斷行處，網頁會拿掉）、l 讚、c 留言、u 遮蔽帳號（前兩字***最後一字）。
- 數字一律用 threads-daily 的 zodiac/score.js 算出來的，不手算。
- 視覺定稿（2026-12-16）：夢幻星空，深藍到玫瑰色晚霞、金色星點、真的星座連線圖（scripts/sky.py）。圖卡右上是當週第一名的星座圖。每週只換資料，不改版型。
