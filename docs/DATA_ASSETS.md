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
| `stock_daily`（Supabase） | 是（2026-12-11 SQL 實測） | 是（2026-05-04 ~ 2026-12-10，僅約 7 個月） | 是（有重大品質問題，見下） | 限制性重用：須先剔除 6 個錯誤價格日與 7 個陳舊日；歷史太短，不足以做跨市況回測 |
| `stock_validation`（Supabase） | 是（同上） | 是（2026-05-07 ~ 2026-12-10，含週末重複列） | 是 | 不可當預測訊號：結果欄是同日狀態比對，不是對未來的預測 |
| `tw-daytrade` Blobs | 是（文件加實測，store 名稱有誤） | 是（見下） | 否 | 部分可重用 |
| `stock-point` Blobs | 部分（由程式碼與 `tw-daytrade` 整合文件推得，無獨立 schema 文件） | 是（5 天自動掃描） | 否 | 待確認 |

### `stock_view`（`haubar/stock_view`，main，最新 commit 2026-09-06）

- 只讀取 Supabase REST，沒有寫入程式。`stock_daily`、`stock_validation` 由誰、何時、如何寫入，不在已盤點的任何 Repo 內，**來源與排程待確認**。
- 前端憑證透過 `VITE_SUPABASE_KEY` 送進瀏覽器，是公開 key，實際權限取決於 RLS（待確認，不要自行調整權限）。
- 法人資料不經 Supabase，透過 Cloudflare Worker proxy（`twse-proxy.kerker.workers.dev`）取自 TWSE。

欄位（前端 select 推得，已於 2026-12-11 以 SQL 驗證；前端引用的欄位全部存在，另有未被前端引用的欄位）：

| 表 | 實際欄位（型別） |
|---|---|
| `stock_daily` | `id` bigint PK、`trade_date` date、`stock_id` text、`stock_name` text、`volume` bigint、`open_price`/`high_price`/`low_price`/`close_price`/`price_diff`/`pe_ratio` numeric、`created_at` timestamptz default now()。`id`、`trade_date`、`stock_id` NOT NULL，其餘可為 NULL |
| `stock_validation` | `id` bigint PK、`trade_date` date、`stock_id` text、`stock_name` text、`close_price`/`price_diff`/`change_pct` numeric、`short_pred`/`mid_pred`/`long_pred`/`kd_pred`/`macd_pred` text（**前端未引用**）、`short_result`/`mid_result`/`long_result`/`kd_result`/`macd_result` text、`comment` text、`created_at` timestamptz default now()。`id`、`trade_date`、`stock_id` NOT NULL，其餘可為 NULL |

索引：兩表皆只有 `id` 主鍵加 `trade_date`、`stock_id` 各自單欄 btree 索引。**沒有 `(stock_id, trade_date)` 唯一約束**；目前實測無重複，但資料庫層沒有防止重複寫入。沒有 table／column comment。

### Supabase 盤點結果（2026-12-11，唯讀 SQL，MCP 連線）

| 項目 | `stock_daily` | `stock_validation` |
|---|---|---|
| 總筆數 | 212,287 | 231,595 |
| 日期範圍 | 2026-05-04 ~ 2026-12-10 | 2026-05-07 ~ 2026-12-10 |
| 不同日期數 | 156 | 212（含 61 個週末日；64 個日期不在 `stock_daily`） |
| 股票數 | 1,491 | 1,102 |
| 年度分布 | 僅 2026 | 僅 2026 |
| `(stock_id, trade_date)` 重複 | 0 | 0 |
| 價格欄 NULL | open/high/low/close 各 1,694（0.8%）；volume 1,229 | close 471 |
| 其他 NULL | `price_diff` 18,401、`pe_ratio` 78,269（36.9%） | `change_pct`／`price_diff` 16,011；`*_pred` 78,061 |
| 異常值 | volume=0 一列、high<low 一列 | - |

股票代碼組成（`stock_daily`）：4 碼數字 1,162、5 碼數字（多為 ETF）113、6 碼數字 62、含英文字母 154（特別股、ETF 如 `00400A`、`2887Z1`）。**含 ETF、特別股與權證類代碼，研究前須自行篩選母體。**

每日筆數：最近 100 日多為 1,380~1,399 檔。

#### 品質問題（已實測）

1. **6 個錯誤價格日**：2026-05-15、05-18、06-02、06-03、07-07、07-08，每日約 770~830 檔日對日變動超過 20%（全部超過 20% 的 4,813 組中幾乎都在這些日期）。例：2330 在 05-15 收盤 203.5，前後日皆約 2,2xx；2317 在 07-07 為 84.4，前後日約 240。這些日期的價格與前後日不連續，**疑似整批錯誤來源或錯位，原因未知**。
2. **7 個整日陳舊日**：2026-07-10、09-02、09-25、09-28、10-09、10-23、10-26，全部約 1,364 檔的收盤價與前一日完全相同，疑似資料源回傳前一日資料，或寫入端在休市日也執行。成因未確認。
3. **2026-09-07 ~ 09-11 缺 287 檔**：缺的皆為 5～6 碼代碼（ETF／特殊代碼），09-14 全部補回。
4. **`price_diff` 是絕對值，沒有正負號**（例：2330 下跌 10 元，`price_diff` = 10）。要漲跌請用 `close_price` 自行計算。
5. **`stock_validation` 週末與假日也有資料**：每個日曆日寫入一次，週末列的 `close_price` 與週五相同（抽樣 1,097／1,097 檔相同）。使用時必須與 `stock_daily` 的交易日 join，否則樣本被重複計算。
6. **缺漏（手冊第 11 步）**：以 156 個日期作為市場日期集合，缺漏最多的前 15 檔各缺 34 個日期，原因未查（可能是中途缺資料，也可能是上市下市區間造成），需搭配上市下市區間才能判斷，未逐檔分析。
7. **RLS**：兩表皆啟用 RLS，但 policy 對 `public` 角色開放：`stock_daily` 有 `allow select`（true）、`allow insert`（true）、`allow delete`（true）；`stock_validation` 為 `allow all`（true）。**持有前端 anon key 的人可以新增或刪除資料（`stock_daily` 無 UPDATE policy，`stock_validation` 可任意改寫）**。這是資料完整性風險，本次未調整任何權限，只記錄。

#### 價格定義（初步抽樣）

- **推定為未還原價**。排除上述壞日後，`|close - 前日 close|` 與 `price_diff`（推測為交易所以除權息後參考價計算的漲跌）不一致的僅 265 筆，其中 236 筆為實際價差大於 `price_diff`，與除權息日的行為一致。這是間接推論，未逐筆對照除權息行事曆，**未直接確認**。
- 成交量單位：2330 的 `volume` 約 2,000 萬~6,000 萬，推測為股數，未對照交易所數據確認。

#### 下市股票

- 92 檔的最後日期早於 2026-12-10（共 1,003 列，多數 89 檔在 30 日前結束），表示資料中**保留了已停止交易的股票，不是只含現存股票**。但只覆蓋 7 個月，無法評估長期存活者偏誤；另 136 檔在 05-04 之後才出現（新上市或新增標的）。
- 此數字只是「最後日期落後」，不等於都是下市，也可能是停止寫入或代碼變更，未逐檔查證。

#### 寫入端線索

- 資料庫內**沒有 trigger、沒有自訂 function、沒有 `pg_cron`**（已安裝的 extension 只有 `pg_stat_statements`、`pgcrypto`、`plpgsql`、`supabase_vault`、`uuid-ossp`）。寫入端在資料庫外部，推測是外部排程呼叫 REST（RLS 開放 INSERT 也與此相符），**具體程式與排程平台未確認**。
- `stock_daily.created_at` 集中在 UTC 12:15 前後（台北約 20:15），與交易日同一天。
- `stock_validation.created_at` 固定在 UTC 15:05 前後（台北約 23:05），每個日曆日一次，與 `trade_date` 同一天。05-07 的列是 05-08 08:42 UTC 批次補寫，表示起始日期是回補。
- 兩表**沒有 `updated_at`**，因此無法排除列被事後原地改寫。

#### `stock_validation` 欄位語意與前視偏誤

- `*_pred` 是帶 emoji 的狀態字串：short「🚀 短期多頭／📉 短期空頭」、mid「📈 中期多頭／📉 中期空頭」、long「🌟 長期多頭／☕ 等待觀察」、kd 只有「❄️ 弱勢死叉」、macd「🔥 金叉多頭／❄️ 弱勢空頭」，另有 `-` 與 NULL。
- `*_result` 僅有 `⭕ 準`、`❌ 錯`、`-` 三種值，沒有 NULL。`-` 佔 134,885 列（58.2%）。
- **以 `short_result` 實測**：96,710 筆非 `-` 的判定列，**全部發生在 `change_pct > 0` 的列**；且 `⭕` 完全等於「`short_pred` 為多頭」，`❌` 完全等於「`short_pred` 為空頭或其他」，與前一日的 `pred` 無關。也就是 `⭕／❌` 是**同一天預測狀態與同日漲跌的比對，不是對未來報酬的驗證**。「勝率」會被「上漲日有多少比例處於多頭狀態」主導。
- `kd_result` 全部為 `❌` 或 `-`，**沒有任何 `⭕`**，因 `kd_pred` 從未出現多頭值。這是邏輯限制或缺陷，不能解讀為 KD 準確率 0%。
- `mid`、`long`、`macd` 沒有逐一做上述交叉驗證，僅推測結構相同，**未確認**。
- 判定列比例隨時間下降：2026-05 每日約 570／1,085 檔，2026-12 約 274／1,098 檔；`*_pred` 非 NULL 的列在 12 月每日只有約 299 檔。原因未知。
- **前視偏誤判斷**：寫入時間（交易日當晚 23:05）早於任何未來日期，未發現直接使用未來價格的證據，所以沒有典型的「用未來資料」前視偏誤。但判定只出現在上漲日，等於以結果條件化，屬於**結果條件選樣偏誤**；且 `result` 不能當作隔日交易訊號。若要使用，只能使用 `*_pred` 並自己用 `stock_daily` 重新算未來報酬，且須先剔除壞日與週末重複列。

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
- 2026-12-11 的掃描：TWSE 正常（1335 檔），**TPEx 逾時失敗**，**法人資料解析為空**，因此沒有建立法人快照。
- 法人資料根因（已用實測支持）：自 2026-08-25 起，每日掃描（UTC 06:10，之後 06:30，即台灣 14:10／14:30）幾乎每天回報「法人解析結果是空的」。2026-12-11 15:52 直接查 TWSE T86：前一交易日 12/10 `stat=OK`，當日 12/11 回「沒有符合條件的資料」。結論是**掃描時間早於 T86 發布時間**，不是格式或解析錯誤。實測 2026-12-11 的 T86 於 16:21 發布（僅單日樣本，輪詢間隔 60 秒），排程已改至 18:00。
- 因此 2026-08-12 ~ 09-10 的 23 個法人快照不可能來自每日掃描，推測來自手動的 `backfill-institutional`，**未驗證**。每日法人因子在多數日子是中性值，使用 `tw-daytrade` 歷史訊號或回測時，法人因子不可視為有效。
- 文件與程式不一致：`tw-daytrade/docs/BLOB_DATA_SCHEMA.md` 寫 `volume-history`、`trading-calendar-cache`，程式實際使用 `volume-archive`、`trading-calendar`。
- `stock-point` 的自動掃描歷史只有 5 天，不能當歷史資料來源。
- 上櫃資料來源不穩定，任何用到上櫃的研究都要先處理缺漏。

### 可重用性初判

| 需求 | 建議 |
|---|---|
| 歷史日線研究 | `stock_daily` 只有 2026-05-04 起約 7 個月、未還原價、含 6 個錯誤價格日與 7 個陳舊日。僅可用於近期短期研究，須先清洗並篩選母體（排除 ETF、特別股）；不足以做跨市況回測 |
| 驗證結果當回測訊號 | 不可用：`*_result` 是同日狀態比對且只出現在上漲日。若使用 `*_pred`，須自行重算報酬並剔除週末重複列 |
| 成本模型 | 直接參考 `tw-daytrade/netlify/functions/lib/backtest.mjs`，勿重寫 |
| 交易日曆 | 參考 `tw-daytrade` 與 `stock-point` 的 TWSE `holidaySchedule` 作法 |
| 法人籌碼 | `tw-daytrade` 上市部分可用，最長 260 日，上櫃不完整 |
| 選股池 | `stock-point` 120 檔寫死名單不適合當母體 |

### 待確認清單

- [x] 執行 `Supabase_資料盤點操作手冊.md` 並回填筆數、日期範圍、NULL、重複。（2026-12-11 完成第 1~12 步；第 11 步僅取前 100 檔且未逐檔分析）
- [ ] `stock_daily`、`stock_validation` 的寫入端與排程在哪裡。（部分：確認資料庫內無 trigger／function／pg_cron，寫入時間為台北約 20:15 與 23:05；程式與排程平台仍待確認）
- [ ] `*_result` 的預測期間與判定條件，以及是否使用訊號日之後的價格。（部分：`short_result` 已確認是同日比對、未使用未來價格；mid／long／kd／macd 未逐一驗證）
- [ ] `stock_daily` 是否還原權息、是否含下市股票。（部分：推定未還原，間接證據；含已停止交易的 92 檔，但未逐檔查證是否為下市）
- [x] Supabase RLS 與 anon key 權限範圍。（兩表啟用 RLS，policy 對 public 開放 INSERT／DELETE，`stock_validation` 為 ALL；未調整）
- [ ] 6 個錯誤價格日與 7 個陳舊日的成因，以及 `stock_validation` 判定列比例下降的原因。
- [ ] `tw-daytrade` 法人快照 9/10 後停寫的原因，以及 TPEx 逾時的頻率。

## 安全注意事項

不要將資料庫密碼、Supabase service role key、API Token 或 `.env` 檔提交到 Repo。盤點報告只保留 schema 與統計資訊，避免不必要的個人或敏感資料。
