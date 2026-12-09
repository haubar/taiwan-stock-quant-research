# 台股量化研究：Supabase 資料盤點操作手冊

> 目的：以**唯讀方式**確認 `stock_view` 使用的 Supabase 資料表是否足以支援後續量化研究。
>
> 盤點對象：`public.stock_daily`、`public.stock_validation`
>
> 執行原則：先確認 Schema，再執行統計；不修改資料、不新增資料、不調整權限。

---

## 0. 開始前確認

### 需要準備

- 可以登入 Supabase Dashboard 的帳號。
- `stock_view` 專案所使用的 Supabase 專案。
- Supabase Dashboard 的 SQL Editor。

### 開啟 SQL Editor

1. 登入 [Supabase Dashboard](https://supabase.com/dashboard)。
2. 選擇 `stock_view` 實際連線的 Supabase 專案。
3. 左側選單選擇 **SQL Editor**。
4. 點選 **New query**。
5. 每個步驟分開執行，確認結果後再進行下一步。

### 安全注意事項

- 本手冊的 SQL 都是 `SELECT` 查詢，不會修改資料。
- 不要把資料庫密碼、`service_role` key、Access Token 或 `.env` 貼到文件、GitHub 或聊天訊息。
- 分享查詢結果前，確認沒有意外包含個人資料或憑證。
- 如果查詢回傳 `permission denied`，先記錄錯誤，不要自行調整資料庫權限。

---

## 1. 確認資料表是否存在，以及欄位型別

**目的：** 確認兩張表的實際欄位、型別與是否允許 NULL。後續 SQL 應以這一步的結果為準。

執行：

```sql
SELECT
  table_name,
  column_name,
  data_type,
  is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN ('stock_daily', 'stock_validation')
ORDER BY table_name, ordinal_position;
```

### 檢查重點

- 是否查得到 `stock_daily` 與 `stock_validation`。
- `stock_daily` 是否有 `trade_date`、`stock_id`、`stock_name`、`open_price`、`high_price`、`low_price`、`close_price`、`volume` 等欄位。
- `stock_validation` 是否有 `trade_date`、`stock_id`，以及短、中、長期或 KD、MACD 結果欄位。
- 日期欄位是否為 `date`、`timestamp` 或其他型別。
- 哪些欄位允許 NULL。

> `stock_view` 程式目前使用 `stock_daily.trade_date`、`stock_daily.stock_id` 等行情欄位；驗證表的實際欄位仍以本查詢結果為準。

**完成後記錄：** 保存查詢結果，或匯出成 CSV。若欄位名稱與本手冊後續 SQL 不同，先不要直接執行後續查詢，應先依實際欄位調整。

---

## 2. 查詢兩張表的總筆數

**目的：** 確認目前資料量。

```sql
SELECT
  'stock_daily' AS table_name,
  COUNT(*) AS row_count
FROM public.stock_daily

UNION ALL

SELECT
  'stock_validation' AS table_name,
  COUNT(*) AS row_count
FROM public.stock_validation;
```

### 記錄結果

| 資料表 | 總筆數 |
|---|---:|
| `stock_daily` | 待填 |
| `stock_validation` | 待填 |

> 如果資料量很大，`COUNT(*)` 可能需要一些時間。請等待查詢完成，不要因為執行較久就重複送出。

---

## 3. 查詢行情資料的日期範圍與股票數

**執行前提：** 第 1 步確認 `stock_daily` 有 `trade_date`、`stock_id` 欄位。

```sql
SELECT
  MIN(trade_date) AS first_trade_date,
  MAX(trade_date) AS last_trade_date,
  COUNT(DISTINCT trade_date) AS trading_date_count,
  COUNT(DISTINCT stock_id) AS stock_count,
  COUNT(*) AS row_count
FROM public.stock_daily;
```

### 這些數字代表什麼

- `first_trade_date`：資料中最早的交易日期。
- `last_trade_date`：資料中最新的交易日期。
- `trading_date_count`：資料包含幾個不同交易日期。
- `stock_count`：資料包含幾個不同股票代碼。
- `row_count`：總資料筆數。

---

## 4. 查詢驗證資料的日期範圍與股票數

**執行前提：** 第 1 步確認 `stock_validation` 有 `trade_date`、`stock_id` 欄位。

```sql
SELECT
  MIN(trade_date) AS first_trade_date,
  MAX(trade_date) AS last_trade_date,
  COUNT(DISTINCT trade_date) AS validation_date_count,
  COUNT(DISTINCT stock_id) AS stock_count,
  COUNT(*) AS row_count
FROM public.stock_validation;
```

如果 `stock_validation` 沒有 `stock_id`，請不要執行這段；先依第 1 步的實際 Schema 調整，並記錄沒有股票代碼欄位。

---

## 5. 查看每年行情資料分布

**目的：** 確認歷史資料是否集中在少數年度，或某些年度資料特別少。

```sql
SELECT
  EXTRACT(YEAR FROM trade_date)::int AS year,
  COUNT(*) AS row_count,
  COUNT(DISTINCT trade_date) AS trading_date_count,
  COUNT(DISTINCT stock_id) AS stock_count
FROM public.stock_daily
GROUP BY EXTRACT(YEAR FROM trade_date)
ORDER BY year;
```

## 6. 查看每年驗證資料分布

**執行前提：** `stock_validation.trade_date` 存在。

```sql
SELECT
  EXTRACT(YEAR FROM trade_date)::int AS year,
  COUNT(*) AS row_count,
  COUNT(DISTINCT trade_date) AS validation_date_count,
  COUNT(DISTINCT stock_id) AS stock_count
FROM public.stock_validation
GROUP BY EXTRACT(YEAR FROM trade_date)
ORDER BY year;
```

若驗證表沒有 `stock_id`，移除 `COUNT(DISTINCT stock_id)` 這一欄即可。

---

## 7. 檢查行情資料的 NULL

**目的：** 找出關鍵欄位缺值。欄位名稱需先經第 1 步確認。

```sql
SELECT
  COUNT(*) AS total_rows,
  COUNT(*) FILTER (WHERE trade_date IS NULL) AS null_trade_date,
  COUNT(*) FILTER (WHERE stock_id IS NULL) AS null_stock_id,
  COUNT(*) FILTER (WHERE stock_name IS NULL) AS null_stock_name,
  COUNT(*) FILTER (WHERE open_price IS NULL) AS null_open_price,
  COUNT(*) FILTER (WHERE high_price IS NULL) AS null_high_price,
  COUNT(*) FILTER (WHERE low_price IS NULL) AS null_low_price,
  COUNT(*) FILTER (WHERE close_price IS NULL) AS null_close_price,
  COUNT(*) FILTER (WHERE volume IS NULL) AS null_volume
FROM public.stock_daily;
```

### 注意

- `pe_ratio`、`price_diff` 等欄位可能因資料來源或個別股票狀況而合理地沒有值，不應一律視為錯誤。
- 價格或成交量欄位出現 NULL 時，需要再確認資料來源與該欄位定義。
- 如果欄位不存在，請移除該欄位的 `COUNT(*) FILTER` 子句後再執行。

---

## 8. 檢查行情資料是否有重複的股票／日期組合

**目的：** 一般日線資料通常預期每檔股票、每個交易日只有一筆。先找出重複組合，再調查原因。

```sql
SELECT
  stock_id,
  trade_date,
  COUNT(*) AS duplicate_count
FROM public.stock_daily
GROUP BY stock_id, trade_date
HAVING COUNT(*) > 1
ORDER BY trade_date DESC, stock_id
LIMIT 200;
```

如果查詢沒有回傳資料，代表沒有找到重複的 `stock_id + trade_date` 組合。

若有結果，先記錄筆數與樣本，不要自行刪除或更新。

---

## 9. 檢查驗證資料是否有重複的股票／日期組合

**執行前提：** `stock_validation` 有 `stock_id`、`trade_date`。

```sql
SELECT
  stock_id,
  trade_date,
  COUNT(*) AS duplicate_count
FROM public.stock_validation
GROUP BY stock_id, trade_date
HAVING COUNT(*) > 1
ORDER BY trade_date DESC, stock_id
LIMIT 200;
```

如果驗證表設計上允許同一股票同一天有多種模型或版本，需先找出模型識別欄位，再決定正確的唯一組合，不要直接把重複視為錯誤。

---

## 10. 檢查每個交易日有多少筆行情資料

**目的：** 找出資料筆數明顯偏低或異常的日期。

```sql
SELECT
  trade_date,
  COUNT(*) AS row_count,
  COUNT(DISTINCT stock_id) AS stock_count
FROM public.stock_daily
GROUP BY trade_date
ORDER BY trade_date DESC
LIMIT 100;
```

可先觀察最近 100 個有資料的交易日，確認每日股票數是否大致穩定。

> 每日股票數變化不一定代表缺漏，可能受到新上市、下市、停牌、資料來源範圍或抓取失敗影響。

---

## 11. 檢查個股是否缺少市場交易日資料

**目的：** 以 `stock_daily` 中所有股票曾出現過的日期作為暫時的市場日期集合，找出某檔股票未出現在這些日期的情況。

**注意：** 這只是初步檢查，不是真正的交易所行事曆。新上市、下市、停牌或個股無成交等情況可能造成合理差異。正式判斷前仍需有可靠的交易日曆與股票上市／下市區間。

```sql
WITH market_dates AS (
  SELECT DISTINCT trade_date
  FROM public.stock_daily
),
stock_ranges AS (
  SELECT
    stock_id,
    MIN(trade_date) AS first_date,
    MAX(trade_date) AS last_date
  FROM public.stock_daily
  GROUP BY stock_id
),
stock_date_grid AS (
  SELECT
    s.stock_id,
    d.trade_date
  FROM stock_ranges s
  JOIN market_dates d
    ON d.trade_date BETWEEN s.first_date AND s.last_date
),
actual_dates AS (
  SELECT DISTINCT stock_id, trade_date
  FROM public.stock_daily
)
SELECT
  g.stock_id,
  COUNT(*) AS missing_market_dates
FROM stock_date_grid g
LEFT JOIN actual_dates a
  ON a.stock_id = g.stock_id
 AND a.trade_date = g.trade_date
WHERE a.stock_id IS NULL
GROUP BY g.stock_id
ORDER BY missing_market_dates DESC
LIMIT 100;
```

這段查詢可能較耗資源，建議在確認資料量後再執行。它只列出缺漏數較多的前 100 檔股票，不會列出全部缺漏日期。

---

## 12. 檢查驗證結果欄位的分布

**目的：** 確認驗證欄位實際儲存哪些結果值，以及是否有大量 NULL。

**執行前提：** 第 1 步確認以下欄位存在；不存在的欄位請從 SQL 中移除。

```sql
SELECT
  COUNT(*) AS total_rows,
  COUNT(*) FILTER (WHERE short_result IS NULL) AS short_null,
  COUNT(*) FILTER (WHERE mid_result IS NULL) AS mid_null,
  COUNT(*) FILTER (WHERE long_result IS NULL) AS long_null,
  COUNT(*) FILTER (WHERE kd_result IS NULL) AS kd_null,
  COUNT(*) FILTER (WHERE macd_result IS NULL) AS macd_null
FROM public.stock_validation;
```

再分別檢查結果欄位的實際值，例如：

```sql
SELECT
  short_result,
  COUNT(*) AS row_count
FROM public.stock_validation
GROUP BY short_result
ORDER BY row_count DESC;
```

將 `short_result` 依序替換成 `mid_result`、`long_result`、`kd_result`、`macd_result`，逐欄確認結果值的意義。不要在尚未確認定義前，直接把某個值解讀成「成功」或「失敗」。

---

## 13. 整理盤點結果

完成前述查詢後，將結果填入以下清單。

| 項目 | `stock_daily` | `stock_validation` |
|---|---|---|
| 總筆數 | 待填 | 待填 |
| 最早日期 | 待填 | 待填 |
| 最新日期 | 待填 | 待填 |
| 日期數量 | 待填 | 待填 |
| 股票數量 | 待填 | 待填 |
| NULL 情況 | 待填 | 待填 |
| 重複組合 | 待填 | 待填 |
| 年度分布 | 待填 | 待填 |
| 可重用性 | 待評估 | 待評估 |

### 初步判斷原則

- **歷史期間足夠：** 是否涵蓋預計研究的市場狀態與回測期間。
- **股票範圍足夠：** 是否包含研究需要的上市股票，並留意下市股票是否缺失。
- **資料品質可接受：** 日期、股票代碼、價格、成交量等關鍵欄位缺漏與重複情況是否可解釋。
- **時間定義正確：** 必須知道資料何時實際可取得，避免回測使用當時尚未公開的資訊。
- **價格定義清楚：** 確認是否還原權息、是否有除權息調整，以及成交量單位。
- **驗證定義清楚：** 確認各結果欄位的計算期間、成功條件與訊號產生時間。

不要只因資料筆數很多，就判定資料可以直接用於回測。

---

## 14. 把結果交回研究專案整理

建議回傳以下內容：

1. 第 1 步的兩張表 Schema 結果。
2. 第 2～6 步的筆數、日期範圍、股票數與年度分布。
3. 第 7～9 步的 NULL 與重複檢查結果。
4. 第 10～12 步的每日分布、缺漏初查與驗證值分布。
5. 執行時遇到的錯誤訊息（請先確認沒有憑證或敏感資訊）。

可以直接將 SQL Editor 的結果複製貼上；若資料量很大，優先提供彙總結果，不需要貼出整張行情明細。

收到結果後，下一步會是：

1. 判斷 `stock_daily` 是否可作為共用歷史行情資料。
2. 判斷 `stock_validation` 是否可作為歷史驗證資料，或需要重新確認定義。
3. 對照 `tw-daytrade`、`stock-point` 的資料需求，找出可重用欄位與真正缺少的資料。
4. 更新量化研究 Repo 的 `docs/DATA_ASSETS.md`，保留盤點日期與結論。

---

## 執行進度勾選

- [ ] 確認 Supabase 專案與 SQL Editor
- [ ] 查詢兩張表的 Schema
- [ ] 查詢兩張表總筆數
- [ ] 查詢行情日期範圍與股票數
- [ ] 查詢驗證日期範圍與股票數
- [ ] 查詢年度分布
- [ ] 檢查行情 NULL
- [ ] 檢查行情重複
- [ ] 檢查驗證重複
- [ ] 檢查每日資料筆數
- [ ] 初步檢查個股日期缺漏
- [ ] 檢查驗證結果值與 NULL
- [ ] 整理結果並回傳

**本手冊只定義資料盤點流程，不代表已完成資料品質驗證，也不授權任何資料庫修改。**
