# 波浪點位：即時報價轉接

happydog.tw/wave/ 盤中要讀證交所即時成交價，瀏覽器不能直接讀，經這個函式轉一手。不需要任何 secrets。

部署（做一次）：Supabase 後台 → Edge Functions → Deploy a new function → Via Editor
- 名稱：`wave-quote`
- 貼上 index.ts 全部內容
- 關掉 Verify JWT
- Deploy

CLI：`supabase functions deploy wave-quote --no-verify-jwt`

測試：打開 https://jcqjuxdfauoogggvmvsb.supabase.co/functions/v1/wave-quote?q=quote&codes=t00,2330
