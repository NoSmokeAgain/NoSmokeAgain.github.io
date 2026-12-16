# 脆友下一站（國外旅遊目的地週榜）
每週一個 `data/<年>-w<ISO週>.json`，跑 `python3 next-stop/scripts/build.py`，再跑 `python3 tools/build_site.py --home`。同一週重跑覆蓋同一頁，網址固定 https://happydog.tw/next-stop/<week>/ 。
產生：總覽頁、每週頁（card.png、og.png）、目的地頁 /next-stop/<id>/（內容用最近上榜那週，往下保留前四週）、年度頁 /next-stop/<年>/（滿兩週才有）、sitemap、game.json、首頁縮圖。
- `data/places.json`：id → [國家, 地名]，新地點先加在這裡。id 不要改，改了網址就變。
- 週檔欄位：week、date、published（首次發布日）、month、range、posts（採計篇數）、found（抓到篇數）、summary、rows（10 筆，依 n 由大到小）、more（第 11–20 名 [id, 留言數]）、out（沒列入的單篇爆文）。
- rows：id、n 留言數、k 愛心數、p 貼文數、q 圖卡兩行（每行約 13 字）、note 一句話、seo 目的地頁標題用的搜尋字（當週真的有人在問的）、points（4–5 則：t 標題、k 愛心、n 留言、x 改寫後的內容）。
- cap：單篇留言最多計幾則（2026-12-19 起 200）。有寫才會出現在圖卡和規則說明，n 是計上限後的加總。
- 排名規則：近 7 天、單篇 15 則留言以上、講的是去那裡旅遊；業配、離題、重複轉貼、外文貼文不算；每地至少 5 篇。依留言數加總。札幌、小樽併入北海道。
- 年份不用寫在 range，程式用 tools/dates.py 依 date 補（跨年會寫成 2026/12/29–2027/1/4）。
- 內容只寫貼文或留言真的有的，改寫，不放帳號和貼文連結。
- 視覺定稿（2026-12-15）：炭黑 #191b1f、細線、明體標題與地名，金色 #c9ad78 只給前三名和航線。不要改回黃底或綠底。圖卡右上航線圖由 routemap.card_map 產生。
- `data/geo.json`：地點 id → [經度, 緯度]，航線圖用。新增地點時 places.json 和 geo.json 都要加；build.py 會印出缺哪個。超出東亞範圍的會列在地圖下方。
- 目的地頁和抽籤頁的費用，都讀 trip-draw/index.html 的 CITIES 估價；抽籤頁 <!--seo:list--> 之間由 build.py 產生，不要手改。
- `latest.json`：最新一週排名（1–20 名）與已有頁面的地點，trip-draw（下一站抽籤）開頁時讀取，用來顯示本週名次和「本週脆友 Top 10」名單。build.py 若印出「下一站抽籤還沒有這些城市」，到 trip-draw/index.html 補 CITIES、TEASE、AP、NS 四處。
- 每週更新注意：(1) 新地點要同時加 places.json、geo.json、threads-daily 的 travel/match.json；(2) build.py 每次都會重寫 trip-draw/index.html 的費用表，commit 時要一起加 trip-draw；若補了新城市到抽籤遊戲，補完再跑一次 build.py；(3) 圖卡 card.html、style.css、routemap.py 是定稿，每週只換資料，q 太長就縮短文字，不改版型。
- 收集、判讀、自我學習的步驟在 threads-daily README 的 travel 段「收集與判讀流程」，跟排程提示寫的搜尋清單不同時以那裡為準。新地點用 `travel/learn.py add-place` 加，會一次寫好 match.json、places.json、geo.json。
