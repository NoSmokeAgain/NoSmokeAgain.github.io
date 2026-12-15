# 脆友電影週榜
每週一個 `data/<年>-w<ISO週>.json`，跑 `python3 movie-rank/scripts/build.py` 產生該週頁、圖卡 card.png（討論度）與 card2.png（好評 vs 負評）、分享圖 og.png、總覽頁、sitemap、首頁縮圖。同一週重跑會覆蓋同一頁。
欄位：week、date、range、summary（頁面導言）、rows（依 n 由大到小：slug 錨點、t 片名、type 院線／Netflix／二輪、n 討論數、star 星等或 null、label star 為 null 時顯示的字、bo 票房或上映狀態、good／bad [說法, 遮罩帳號, 讚數, 留言數] 或 null、note 網頁用 2–3 句）。
網址固定：https://happydog.tw/movie-rank/<week>/
