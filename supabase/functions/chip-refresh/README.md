# 籌碼選股：手動更新按鈕

網頁 happydog.tw/chip-screener/#admin 會出現隱藏面板，輸入密碼後觸發 GitHub Actions 更新資料。
金鑰只存在 Supabase，網頁上看不到。一小時內跑過（含排程）就不能再按。

## 設定（做一次）

1. GitHub 建立金鑰：Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token
   - Repository access：Only select repositories → `NoSmokeAgain.github.io`
   - Permissions → Repository permissions → **Actions：Read and write**（其他都不用）
   - 期限選 1 年
2. 設定 secrets（密碼自己取，建議 12 字以上）：

       supabase secrets set GITHUB_TOKEN=github_pat_xxx CHIP_ADMIN_PASSWORD=你的密碼

3. 部署：

       supabase functions deploy chip-refresh --no-verify-jwt

不用 CLI 也可以：Supabase 後台 → Edge Functions → Deploy a new function → Via Editor，名稱 `chip-refresh`，貼上 index.ts，
關掉 Verify JWT；Secrets 在 Edge Functions → Secrets 新增上面兩個。
