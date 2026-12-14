// 從 michelin/index.html 的資料區塊取出餐廳清單，輸出 JSON（給 build_seo.py 用）
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const a = src.indexOf("const YEARS=");
const b = src.indexOf("const SCROLLS=");
if (a < 0 || b < 0) throw new Error("找不到資料區塊");
const code = src.slice(a, b) + `
;JSON.stringify({years:YEARS,now:NOW,selYears:SEL_YEARS,list:LIST.map(r=>({name:r.name,district:r.district,cuisine:r.cuisine,
  cat:cat(r),star:(r.y[NOW]&&r.y[NOW].k==="star")?r.y[NOW].s:0,green:!!(r.y[NOW]&&r.y[NOW].g),
  last:lastYear(r),price:priceOf(r),coins:coins(r),hist:history(r),maps:maps(r)}))})`;
process.stdout.write((0, eval)(code));
