# Threads 吵架週榜
每週一個 `data/<年>-w<ISO週>.json`，跑 `python3 threads-debate/scripts/build.py` 產生該週頁、圖卡 card.png、分享圖 og.png、總覽頁、sitemap、首頁縮圖。同一週重跑會覆蓋同一頁。
欄位：week、date（更新日 YYYY-MM-DD）、range、asof、posts、summary（1–2 句，頁面導言）、rows（5 題，依 n 由大到小：t 題目、n 留言數、k 讚數、c 起因（句尾不加句號）、a／b [說法, 遮罩帳號, 讚數]、note 網頁用的 2–3 句補充）、calm（留言多但一面倒，最多兩句）。
圖卡不會用到 summary 和 note。網址固定：https://happydog.tw/threads-debate/<week>/
