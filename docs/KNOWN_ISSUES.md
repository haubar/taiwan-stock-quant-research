# 已知問題紀錄

只記錄、不修。判斷原則：不影響本專案功能的問題先記錄；只有阻擋研究功能時才處理。最後更新：2026-12-11。

## 影響研究功能（需在 Phase 1 處理或繞過）

| # | 位置 | 問題 | 影響 | 處理方式 |
|---|---|---|---|---|
| 1 | Supabase `stock_daily` | 只有 2026-05-04 ~ 12-10，未還原價 | 無法做跨市況回測 | 補資料，見 `DATA_GAP_RECOMMENDATION.md` |
| 2 | Supabase `stock_daily` | 6 個價格錯誤日（05-15、05-18、06-02、06-03、07-07、07-08），7 個陳舊日（07-10、09-02、09-25、09-28、10-09、10-23、10-26） | 報酬計算失真 | 研究時剔除這些日期；成因未知 |
| 3 | Supabase `stock_validation` | `*_result` 是同日漲跌對照，不是對未來的驗證；`kd_result` 邏輯缺陷（無 ⭕） | 不可當訊號或準確率 | 只用 `*_pred`，自行用 `stock_daily` 重算報酬 |
| 4 | Supabase `stock_validation` | 每個日曆日都寫入，週末列收盤價複製週五 | 重複計算 | 與 `stock_daily` 的交易日 join |
| 5 | Supabase 兩表 | `price_diff` 為絕對值，無正負號；無唯一約束；OHLC NULL 約 0.8%；母體含 ETF、權證 | 資料清洗成本 | 在標準化層處理 |
| 6 | `tw-daytrade` `volume-archive` | 只保留約 15 個交易日 | 不能當歷史資料來源 | 不使用，改用補進來的歷史 |
| 7 | `stock-point` | 股票池寫死 120 檔；自動掃描歷史僅 5 天 | 選樣與存活者偏誤 | 不當母體 |

## 不影響本專案功能（僅記錄）

| # | 位置 | 問題 | 狀態 |
|---|---|---|---|
| 8 | Supabase RLS | 兩表對 `public` 開放 insert／delete，`stock_validation` 還可 update | 風險：任何持 anon key 者可改資料。未處理，建議之後收緊 policy 並改由 server 端寫入。若研究改用這兩張表，需先確認資料未被竄改 |
| 9 | `tw-daytrade` 法人資料 | 掃描排程 14:30 早於 T86 發布，法人因子長期為中性值，8/25 起無每日快照 | 排程已於 2026-12-11 改為 18:00（`edc7585`），T86 實測 2026-12-11 於 16:21 發布，18:00 有足夠緩衝。**首次成功尚未驗證**，預計 2026-12-14 檢查。歷史缺口未補（`backfill-institutional`） |
| 10 | `tw-daytrade` TPEx | 12-11 掃描 TPEx 逾時失敗 | 頻率未統計，未處理 |
| 11 | `tw-daytrade/docs/BLOB_DATA_SCHEMA.md` | store 名稱寫錯：`volume-history`（實為 `volume-archive`）、`trading-calendar-cache`（實為 `trading-calendar`） | 未修 |
| 12 | `tw-daytrade` `trading-calendar` store | 0 筆資料，日曆快取未使用或另有寫入位置 | 未查 |
| 13 | `stock_daily` / `stock_validation` | 寫入端程式與排程平台未知，資料庫內無 trigger、function、pg_cron | 未查；兩表沒有 `updated_at`，無法排除事後改寫 |
| 14 | `stock_validation` | 判定列比例隨時間下降（05 月每日約 570/1,085，12 月約 274/1,098） | 成因未知 |
| 15 | `tw-daytrade`、`stock-point` 文件 | FinMind 額度寫法互相矛盾（300／600 每小時 vs 每日 600） | 實測 Free 為每小時 600 次、無每日上限。文件未修 |
| 16 | `quant-overnight` 資料 | 每天約 5 檔「有成交量但無收盤價」（例如 1418 東華僅成交 7 股、3 筆），價格維持 NULL，不填補 | 完整性檢查要標記這類列，建模時排除 |
| 17 | `quant-overnight` `stocks` | 有 6 檔 TWSE 被分類為 `warrant`，尚未逐檔確認 | 不影響一般股票母體，待查 |
| 18 | `quant-overnight` 回補 | 只存 `kind=stock`（約 1,985 檔），ETF、特別股、ETN 不在 `daily_market`，需要時重跑任務補入 | 為節省 Supabase 免費版 500 MB 容量的取捨 |
| 19 | Supabase 免費版容量 | 實測 `daily_market` 約 135 B/列（籌碼欄位尚未填入），預估 3 年填滿約 285 MB | 填入籌碼欄位後要重新量測 |

| 20 | `quant-overnight` 每日籌碼任務 | 2026-12-11 的籌碼任務在台灣時間 18:37 執行並標示 done，法人已填（1,851 檔）但融資餘額 0 檔。2026-12-12 00:43 時 TWSE `MI_MARGN` 已回傳 1,069 列，**推測**是執行當時官方融資資料尚未公布，任務卻不會因此重試（原因未完整驗證） | 排行頁最新一天的融資顯示「—」；每天最新一天的融資會缺，直到手動補跑；回補完成後 2026-12 融資覆蓋率會低於評估計畫的 95% 門檻 **已修正（2026-12-12，`quant-overnight` `9e87beb`）**：只有一邊有資料時寫入已有部分並標為 failed，由每日排程（回看 4 天、最多 3 次）重試；12-11 的兩個任務已重設為 pending 補抓，補完後需驗證 |
| 21 | `quant-overnight` 畫面 | `hasChipData` 以 `daytrade_volume` 是否有值判斷籌碼是否可用，但當沖資料不匯入（欄位恆為 NULL），所以 `chipsAvailable` 恆為 false：Overnight 頁永遠顯示「當沖、融資與法人資料尚未匯入」黃色提示，且說明文字仍把「當沖比例 25% 以上」列為分數條件，排行頁「當沖」欄恆為「—」 | 提示與實際不符（法人與融資已匯入），分數實際最高為 3；待決定判斷改用法人／融資欄位，並移除當沖相關文字 **已修正（2026-12-12，`quant-overnight` `3ddc828`）**：改用法人買賣超判斷，移除當沖欄位、排序選項與說明 |
