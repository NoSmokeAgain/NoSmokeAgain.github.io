# 脆友電影週榜

> 風控（Ellis 2026-12-18）：抓文前先確認內建瀏覽器登入的不是發文帳號 happydog.tw（讀頁面左側個人檔案連結 `a[href^="/@"]`）；是的話不要抓，PushNotification「電影週榜：瀏覽器登入的是發文帳號 happydog.tw，為了避免被封沒有抓文，請改用另一個帳號登入內建瀏覽器」並停止。主文第一行不能跟前 3 期一樣或只換片名數字，結尾句不要連兩期相同，留言文字也要換說法。完整規則見 threads-daily README「全部週榜共通規則」。
每週一個 `data/<年>-w<ISO週>.json`，跑 `python3 movie-rank/scripts/build.py` 產生該週頁、圖卡 card.png（討論度）與 card2.png（好評 vs 負評）、分享圖 og.png、總覽頁、sitemap、首頁縮圖。同一週重跑會覆蓋同一頁。
欄位：week、date、range、summary（頁面導言）、rows（依 n 由大到小：slug 錨點、t 片名、type 院線／Netflix／二輪、n 討論數、star 星等或 null、label star 為 null 時顯示的字、bo 票房或上映狀態、good／bad [說法, 遮罩帳號, 讚數, 留言數] 或 null、note 網頁用 2–3 句）。
網址固定：https://happydog.tw/movie-rank/<week>/

## 自我學習（learn/）
每週流程：
1. 讀 `learn/lexicon.json`：每部片的搜尋詞、別名、必含詞、排除詞，加上上週發現的新片候選（`film_candidates`）、探索搜尋詞。
2. 用 `learn/crawler.js` 在 Threads 爬每部片和每個探索搜尋詞，存到私人 repo threads-daily 的 `movie/raw/<週>/<片>.json`（有完整帳號，不放公開網站）（不相關的貼文也存，拿來學雜訊）。
3. 逐篇複核候選評論，改判的寫進 threads-daily 的 `movie/reviews/<週>.json`（pos／neg／noise／pre＝上映前）。
4. 跑 `python3 movie-rank/scripts/learn.py <週> <threads-daily>/movie`：算討論數、星等、連續上榜、名次變化，輸出 threads-daily 的 `movie/stats/<週>.json`；同時把新片、別名、排除詞、情緒詞累積成候選，出現夠多次才升級進 lexicon。過程記在 `learn/log.md`。
5. 依 stats 寫 `data/<週>.json`，跑 build.py 出頁面和圖卡。
