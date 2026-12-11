# Overnight 訊號評估計畫（回補前先定標準）

寫於 2026-12-12，在看到籌碼回補後的統計結果之前。目的：避免看完結果才調整標準。

## 要回答的問題

法人與融資欄位補齊後，哪些旗標能區分「隔日沖疑似股」與同期基準，足以顯示偏多／偏空？

## 評估資料

- 範圍：2024-07-09 到 2026-12-10（T+1 需要隔日資料）。
- 切分：樣本內 2024-07-09～2025-12-31；樣本外 2026-01-01～2026-12-10。標準在樣本內定、樣本外驗證，兩段都要通過。
- 母體沿用 `quant.signal_rows`：一般股票、成交量 ≥ 100 萬股、有前收。

## 預先指定的假設（只測這 3 個，不事後增加）

| 編號 | 組別（旗標成立） | 基準 |
|---|---|---|
| H1 | `f_margin`（融資餘額單日增 ≥ 3%） | 同期 `f_margin` 不成立 |
| H2 | `f_price and f_volume`（大漲且爆量） | 同期未同時成立 |
| H3 | `f_price and f_volume and f_margin` | 同期 `f_price and f_volume` 成立但 `f_margin` 不成立 |

`f_daytrade` 不納入：上櫃個股當沖資料取不到，欄位維持 NULL。法人欄位（`foreign_net`、`trust_net`、`dealer_net`）目前不在訊號內；要納入須另開假設並重新計算顯著門檻，不在這一輪做。

## 結果指標（三個皆為比例，T+1 相對 T 日收盤）

- `gap_down_pct`：開盤低於前收
- `fade_pct`：開高後收盤低於開盤
- `next_down_pct`：收盤低於前收

主要指標只看 `next_down_pct`（對應「隔天偏空」）。其餘兩個為輔助，不單獨作為顯示依據。

## 通過標準（全部成立才算有區分力）

1. 樣本數：組別與基準在兩段期間各 ≥ 200 筆。
2. 效果量：組別與基準的 `next_down_pct` 差距 ≥ 5 個百分點，且兩段期間方向相同。
3. 顯著性：兩比例 z 檢定，|z| ≥ 2.39（3 個假設的 Bonferroni 校正，雙尾 α = 0.05/3）。兩段都要達到。
4. 不通過就不在畫面顯示偏多或偏空，只顯示歷史統計與樣本數。

## 已知限制（需在畫面或報告註明）

- 同一天多檔股票的結果相關（大盤漲跌共同影響），實際有效樣本比筆數少，z 值會偏樂觀。所以門檻採較嚴格的校正。
- 統計只描述歷史，不是預測或買賣建議。
- 只涵蓋約 2.4 年，經歷的行情種類有限。

## 查詢

```sql
-- 以 service_role 在 quant schema 執行；把 :from / :to 換成期間
with r as (
  select *,
    (next_close_x100 < close_x100) as down,
    (next_open_x100 < close_x100) as gap_down,
    (next_open_x100 > close_x100 and next_close_x100 < next_open_x100) as fade
  from quant.signal_rows(:from, :to)
  where next_open_x100 is not null and next_close_x100 is not null
),
g as (
  select 'H1' as h, f_margin as in_group, down, gap_down, fade from r
  union all
  select 'H2', (f_price and f_volume), down, gap_down, fade from r
  union all
  select 'H3', f_margin, down, gap_down, fade from r where f_price and f_volume
)
select
  h, in_group,
  count(*) as n,
  avg(down::int) as next_down_pct,
  avg(gap_down::int) as gap_down_pct,
  avg(fade::int) as fade_pct
from g
group by h, in_group
order by h, in_group;
```

z 值由 `n` 與 `next_down_pct` 算：`z = (p1 - p2) / sqrt(p(1-p) * (1/n1 + 1/n2))`，`p` 為合併比例。

H3 那一段的 `where` 只作用在自己的 `select`，是在「大漲且爆量」內部比較 `f_margin` 成立與否。此查詢尚未實際執行（回補完成前籌碼欄位不完整），首次執行時先確認 H1 的 n 加總等於母體筆數。

## 執行順序

1. 回補完成。
2. 先檢查籌碼欄位非 NULL 比例，母體與評估相同（一般股票、成交量 ≥ 100 萬股、有收盤價）。**任何月份的法人欄位（`foreign_net`、`trust_net`、`dealer_net`）或 `margin_balance` 低於 95%，就先查原因並補齊，不跑評估。** `daytrade_volume` 預期為 0%（不做當沖），不列入門檻。查詢（唯讀，以 MCP 或 SQL Editor 執行；全表掃描可能逾時，可分段縮小日期）：

```sql
select to_char(d.trade_date,'YYYY-MM') as month,
  count(distinct d.trade_date) as days,
  count(*) as rows_n,
  round(100.0*count(d.foreign_net)/count(*),1) as foreign_pct,
  round(100.0*count(d.trust_net)/count(*),1) as trust_pct,
  round(100.0*count(d.dealer_net)/count(*),1) as dealer_pct,
  round(100.0*count(d.margin_balance)/count(*),1) as margin_pct,
  round(100.0*count(d.daytrade_volume)/count(*),1) as daytrade_pct
from quant.daily_market d
join quant.stocks s on s.stock_pk=d.stock_pk and s.kind='stock'
where d.trade_date >= '2024-07-09' and d.volume >= 1000000 and d.close_x100 is not null
group by 1 order by 1;
```
3. 樣本內、樣本外各跑一次查詢，依上面標準判定。
4. 結果記入 `docs/PROGRESS.md`，不論通過與否。
