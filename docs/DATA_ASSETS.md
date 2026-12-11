# 資料資產盤點

## 目的

建立既有資料資產清冊，確認哪些資料已存在、能否重用，以及是否真的需要補充資料。

## 優先盤點順序

### 1. `stock_view` — Supabase

優先確認以下資料表：

- `stock_daily`
- `stock_validation`

每張表需記錄：

| 項目 | 說明 |
|---|---|
| 欄位與型別 | 欄位名稱、資料型別、nullable、主鍵／索引 |
| 資料筆數 | 總筆數及按年度／月份分布 |
| 日期涵蓋 | 最早與最晚交易日期 |
| 股票涵蓋 | 股票數量、代碼範圍 |
| 缺漏情況 | 日期缺漏、欄位 NULL、重複資料 |
| 更新狀態 | 最近更新時間、更新頻率及失敗紀錄 |
| 價格定義 | 原始價、還原價、調整方式及單位 |
| 可重用性 | 可供哪些研究使用、已知限制 |

### 2. `tw-daytrade`

檢查歷史資料、當沖訊號、進出場規則、交易成本模型及驗證結果。區分原始資料與程式計算出的衍生欄位。

### 3. `stock-point`

檢查評分／選股欄位的定義、計算方式、資料依賴、更新頻率與歷史可用性。

## 建議盤點查詢

以下僅為盤點方向，實際 SQL 需依資料庫 schema 調整。執行前確認連線指向正確環境，全部使用唯讀查詢。

```sql
-- 欄位資訊
select
  column_name,
  data_type,
  is_nullable
from information_schema.columns
where table_schema = 'public'
  and table_name in ('stock_daily', 'stock_validation')
order by table_name, ordinal_position;
```

```sql
-- 每張表筆數（大型資料表可改用估算值）
select 'stock_daily' as table_name, count(*) as row_count
from public.stock_daily
union all
select 'stock_validation', count(*)
from public.stock_validation;
```

日期欄位、股票代碼欄位尚未確認前，不預先提供假定欄位名稱的日期範圍 SQL。取得 schema 後再補上精確查詢。

## 盤點結果

盤點日期：2026-12-11。來源：GitHub 線上版本程式碼與文件（唯讀）。尚未連線任何資料庫，因此資料筆數與日期範圍仍未知。

| 資產 | Schema 已確認 | 日期範圍已確認 | 品質已檢查 | 可重用性 |
|---|---:|---:|---:|---|
| `stock_daily`（Supabase） | 部分（由前端程式推得，待 SQL 確認） | 否 | 否 | 待確認 |
| `stock_validation`（Supabase） | 部分（同上） | 否 | 否 | 待確認，有前視偏誤疑慮 |
| `tw-daytrade` Blobs | 是（文件加實測，store 名稱有誤） | 是（見下） | 否 | 部分可重用 |
| `stock-point` Blobs | 部分（由程式碼與 `tw-daytrade` 整合文件推得，無獨立 schema 文件） | 是（5 天自動掃描） | 否 | 待確認 |

### `stock_view`（`haubar/stock_view`，main，最新 commit 2026-09-06）

- 只讀取 Supabase REST，沒有寫入程式。`stock_daily`、`stock_validation` 由誰、何時、如何寫入，不在已盤點的任何 Repo 內，**來源與排程待確認**。
- 前端憑證透過 `VITE_SUPABASE_KEY` 送進瀏覽器，是公開 key，實際權限取決於 RLS（待確認，不要自行調整權限）。
- 法人資料不經 Supabase，透過 Cloudflare Worker proxy（`twse-proxy.kerker.workers.dev`）取自 TWSE。

欄位（由前端 select 推得，待手冊第 1 步驗證）：

| 表 | 已被程式引用的欄位 |
|---|---|
| `stock_daily` | `trade_date`, `stock_id`, `stock_name`, `open_price`, `high_price`, `low_price`, `close_price`, `volume`, `price_diff`, `pe_ratio` |
| `stock_validation` | `trade_date`, `stock_id`, `stock_name`, `close_price`, `change_pct`, `short_result`, `mid_result`, `long_result`, `kd_result`, `macd_result`, `comment` |

重點發現：

- `*_result` 是帶 emoji 的字串（`⭕` 勝、`❌` 敗、`-` 無資料），不是布林或數值。勝率的算法是 `includes('⭕')`。
- 短／中／長期與 KD／MACD 的預測期間、判定條件，在已盤點的 Repo 內都沒有定義。
- 價格是否還原權息：程式與文件都沒有提及，視為未還原，待確認。
- 週線、月線由日資料在前端聚合，沒有預先計算。

### `tw-daytrade`（`haubar/tw-daytrade`，main，最新 commit 2026-09-11）

不使用 Supabase。資料在 Netlify Blobs，另有 FinMind 與 TWSE／TPEx OpenAPI。

| Store | 內容 | 歷史長度 |
|---|---|---|
| `volume-history` | 每日行情、成交量、相對強弱 | **僅 15 個交易日** |
| `institutional-history` | 法人買賣超快照 | 最多 260 個交易日 |
| `scan-results` | 掃描結果（`latest`、`by-date`） | 不明 |
| `backtest-results` | 隔日開盤買、收盤賣的基準回測 | 不明，由部署日起累積加手動回填 |
| `trading-calendar-cache` | TWSE 交易日曆 | 依年份 |

- 行情覆蓋全市場上市，上櫃欄位在 README 寫「待部署後驗證」。
- 上櫃法人資料只有第一輪候選股（`coverage.tpexIsCandidateOnly = true`），不是完整上櫃。
- 沒有除權息還原邏輯。
- 已有可重用的成本模型（`lib/backtest.mjs`）：手續費 0.1425%（每側）、現股當沖稅 0.15%、滑價預設 0；訊號日 D 收盤後產生、D+1 開盤進、收盤出。
- 已有交易日曆（TWSE `holidaySchedule`）與當沖資格排除邏輯（`day-trade-eligibility.mjs`）。
- 日 K 無法判斷盤中先後，進階策略會標記 `pathAmbiguous`。

### `stock-point`

`haubar/stock-point` 為 private repo，從外部 clone 無權限。已用本機 clone 執行 `git fetch origin` 核對，本機 `main` 與 `origin/main` 同為 `7493a0b`（2026-09-11），內容等同線上版本。

- 資料來源 FinMind `TaiwanStockPrice`，每檔取近 140 天；排程每個交易日 15:30 掃描。
- 股票池寫死：`TWSE_POOL` 90 檔加 `TPEX_POOL` 30 檔，共 120 檔，**不是全市場**。若以此做回測，有選樣偏誤與存活者偏誤。
- `aiScore` 是股票池內的相對排名，不是絕對分數，且只對通過 `passFilter` 的股票計算。
- Blob 寫入 `scan-results`（key `YYYY-MM-DD_market_topN`），欄位 `savedAt`、`results`、`stats`。
- FinMind 免費層每日約 600 次請求，限制回補速度。

### Netlify Blobs 實測（2026-12-11，唯讀，只統計 key 與日期）

| 站台 | Store | Key 數 | 日期範圍 | 備註 |
|---|---|---:|---|---|
| `tw-daytrade` | `scan-results` | 111 | 2026-07-13 ~ 2026-12-11 | 每日掃描持續運作 |
| `tw-daytrade` | `backtest-results` | 88 | 2026-08-10 ~ 2026-12-10 | 約 4 個月的基準回測，可作為樣本內參考 |
| `tw-daytrade` | `volume-archive` | 17 | 至 2026-12-11 | 只保留最近約 15 個交易日，不適合長期回測 |
| `tw-daytrade` | `institutional-history` | 23 | 2026-08-12 ~ **2026-09-10** | **9/10 之後沒有新快照**，掃描仍每日執行 |
| `tw-daytrade` | `trading-calendar` | 0 | - | 空的，日曆快取未被使用或另有寫入位置 |
| `tw-daytrade` | `shared-watchlist` | 1 | - | `current` |
| `stock-point` | `scan-results` | 8 | 2026-06-11 ~ 2026-12-10 | 前 3 筆為手動，自動掃描只有 12-04 起共 5 個交易日 |
| `stock-point` | `watchlist-analysis` | 31 | 2026-09-11 ~ 2026-12-08 | 單股分析 |

重點發現：

- 部署狀態：`tw-daytrade` 最後部署 2026-09-11（`afbbf11`，等於 repo 最新 commit），`stock-point` 同為 9/11，沒有更新的 code 在線上。
- 2026-12-11 的掃描：TWSE 正常（1335 檔），**TPEx 逾時失敗**，**法人資料解析為空**，因此沒有建立法人快照。法人快照停寫很可能與此有關。推測原因是掃描在 14:30（台灣時間）執行，早於證交所 T86 發布時間，**尚未驗證**。
- 文件與程式不一致：`tw-daytrade/docs/BLOB_DATA_SCHEMA.md` 寫 `volume-history`、`trading-calendar-cache`，程式實際使用 `volume-archive`、`trading-calendar`。
- `stock-point` 的自動掃描歷史只有 5 天，不能當歷史資料來源。
- 上櫃資料來源不穩定，任何用到上櫃的研究都要先處理缺漏。

### 可重用性初判

| 需求 | 建議 |
|---|---|
| 歷史日線研究 | 候選為 `stock_daily`，須先確認筆數、期間、還原價與下市股票 |
| 驗證結果當回測訊號 | 暫不可用，須先確認 `*_result` 的產生時間與判定規則 |
| 成本模型 | 直接參考 `tw-daytrade/netlify/functions/lib/backtest.mjs`，勿重寫 |
| 交易日曆 | 參考 `tw-daytrade` 與 `stock-point` 的 TWSE `holidaySchedule` 作法 |
| 法人籌碼 | `tw-daytrade` 上市部分可用，最長 260 日，上櫃不完整 |
| 選股池 | `stock-point` 120 檔寫死名單不適合當母體 |

### 待確認清單

- [ ] 執行 `Supabase_資料盤點操作手冊.md` 並回填筆數、日期範圍、NULL、重複。
- [ ] `stock_daily`、`stock_validation` 的寫入端與排程在哪裡。
- [ ] `*_result` 的預測期間與判定條件，以及是否使用訊號日之後的價格。
- [ ] `stock_daily` 是否還原權息、是否含下市股票。
- [ ] Supabase RLS 與 anon key 權限範圍。
- [ ] `tw-daytrade` 法人快照 9/10 後停寫的原因，以及 TPEx 逾時的頻率。

## 安全注意事項

不要將資料庫密碼、Supabase service role key、API Token 或 `.env` 檔提交到 Repo。盤點報告只保留 schema 與統計資訊，避免不必要的個人或敏感資料。
