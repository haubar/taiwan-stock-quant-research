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

| 資產 | Schema 已確認 | 日期範圍已確認 | 品質已檢查 | 可重用性 |
|---|---:|---:|---:|---|
| `stock_daily` | 否 | 否 | 否 | 待確認 |
| `stock_validation` | 否 | 否 | 否 | 待確認 |
| `tw-daytrade` 資料 | 否 | 否 | 否 | 待確認 |
| `stock-point` 資料 | 否 | 否 | 否 | 待確認 |

## 安全注意事項

不要將資料庫密碼、Supabase service role key、API Token 或 `.env` 檔提交到 Repo。盤點報告只保留 schema 與統計資訊，避免不必要的個人或敏感資料。
