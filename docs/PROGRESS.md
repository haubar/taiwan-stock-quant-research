# 隔日沖專案進度

最後更新：2026-12-11 18:45（台北時間）。下次接續時先讀本文件，再讀 `docs/PRD.md`。

## 一句話現況

價量資料已回補約 586 個交易日並上線；畫面有 5 個分頁；Overnight 頁只靠「大漲＋爆量」兩個訊號，**統計上沒有區分力，不可據此判斷隔天偏多或偏空**。法人、融資匯入程式已寫好但尚未回補（見下方）。分點資料需付費，已決定先保留。

## 系統位置

| 項目 | 位置 |
|---|---|
| 程式（獨立 repo） | `/Users/clark/person/quant-overnight`（`haubar/quant-overnight`，Netlify 自動部署 main） |
| 研究文件（本 repo） | `/Users/clark/person/taiwan-stock-quant-research` |
| 資料庫 | 獨立 Supabase 專案 `quant-overnight`（schema `quant`，MCP 名稱 `supabase-quant`）。專案 ref 未能用 MCP 確認，請在 Dashboard 核對 |
| 登入 | 單一密碼（Netlify 環境變數），畫面規則見下 |

## 已完成

- 資料表 0001、default privileges 0002、訊號函式 0003（`signal_rows`、`signal_stats`，僅 service_role 可執行），皆已套用到資料庫，檔案在 `quant-overnight/supabase/migrations/`。
- 價量回補與每日排程（`twse_prices`、`tpex_prices`）。截至 2026-12-11：586 個交易日、約 109 萬列，另有 24 個 failed、約 105 個 pending 任務待處理。
- 畫面（Tailwind CLI 建置，`npm run build:css`；改 class 後要先建置再 commit）：狀態、排行、分點（空狀態）、Overnight、模型（空狀態）。各區塊有載入效果。
- Netlify secrets scan：因登入密碼是其他程式碼的子字串造成誤報，已用 `SECRETS_SCAN_OMIT_KEYS` 排除該變數。換成長密碼後可移除（見 `netlify.toml`）。
- 測試：`npm test`，目前 53 個通過。

## 重要發現（不要重做）

1. **歷史資料的當沖、融資、法人欄位全是 NULL。** 回補只匯入價量。排行頁這些欄位因此顯示「—」，Overnight 頁會顯示黃色提示。
2. **訊號統計無區分力**（近 1 年，分數 2 對基準）：開高走低 34.4% 對 31.1%，隔日收盤低於前收 49.3% 對 50.5%。
3. **分點資料**：官方免費管道取不到；FinMind 免費方案不可用（2026-12-11 已實測）。FinMind Sponsor 每月 NT$999、資料自 2021-06-30 起、只能依個股或券商查且一次一天；整日批次需 Sponsor Pro 每月 NT$3,330。全市場分點每日約 17 MB（估計），500 MB 放不下，只能存訊號股或每檔前 N 名。**已決定先不付費、先保留。**
4. **官方端點探測（2026-12-10 單日，date 參數有效）**：上市 `T86`、`MI_MARGN`、`TWTB4U`；上櫃 `www.tpex.org.tw/www/zh-tw/insti/dailyTrade`、`margin/balance` 皆可用。上櫃個股當沖找不到（OpenAPI 只有大盤統計與標的清單），因此當沖不做。回溯深度尚未測。
5. TPEx 三大法人表欄位名稱重複，只能靠位置。已用全部 874 列驗證恆等式：外資合計＝外陸資＋外資自營、自營商合計＝自行＋避險、三大法人合計＝外資合計＋投信＋自營商合計，違反 0 列。TWSE `T86` 13,715 列同樣驗證通過。

## 剛完成（尚未 commit、尚未回補）：法人與融資匯入程式

程式與測試已完成（`quant-overnight`，66 個測試通過），**還沒 commit，也還沒對資料庫實際執行**：
- 新資料集 `twse_chips`、`tpex_chips`：每個任務依序請求「法人」與「融資融券」兩個端點後合併。檔案：`src/parsers/chips.mjs`、`src/sources/official.mjs`（`runChipsJob`）、`src/db/repository.mjs`（`upsertChips`）、`src/jobs/process.mjs`、`src/jobs/planner.mjs`。
- 寫入只更新籌碼欄位、只寫該日已有價量列的一般股票；價量尚未寫入時任務標為 failed，之後自動重試（最多 3 次）。同一網站的任務依序處理，價量先於籌碼。
- 欄位對應：`foreign_net`＝外陸資＋外資自營商買賣超（股）；`trust_net`＝投信；`dealer_net`＝自營商合計；`margin_buy/sell/balance`＝資買、資賣、資餘額（張）；`short_sell/cover/balance`＝券賣、券買、券餘額。
- 已用真實回應驗證：2026-12-10 與 2024-07-09 兩天、四個端點格式一致，解析後沒有含 NULL 的列。回溯深度只驗到 2024-07-09，更早的日期未測。
- `buildStatus` 已修正，籌碼任務不會污染每日價量狀態表。
- 修正過一個相容性問題：本機是 Node 18，不能用 `toSorted`。

### 回補狀態（2026-12-11 下班前）

已 commit（`quant-overnight` 的 `6aeee70`）。2026-12-09、12-10 兩天已實際回補並驗證：法人與融資欄位填入約 91 到 94%，價量未被覆蓋，台積電外資與環球晶融資餘額與官方一致。全量回補只跑了很短時間就先停止，其餘約 1,240 個籌碼任務仍是 pending。回補可以隨時中斷、續跑：被中斷而停在 running 的任務超過 10 分鐘會自動被重新領取，已完成的不會重做。預估全量約 1 到 1.5 小時（未實測速度）。

### 接下來你要做的事（需要金鑰，我不碰）

1. （已 commit）
2. 在 `quant-overnight` 目錄執行回補，回補範圍用資料庫已有價量的區間：
   `node scripts/backfill.mjs --from 2024-07-09 --to 2026-12-11 --all`
   會新增約 1,200 個籌碼任務，遇到限流會停止，重新執行即可續跑。每日排程會自動處理之後的日期。
3. 回補完成後，回到 Claude Code 請它重算 Overnight 統計，看有沒有區分力，再決定要不要顯示偏多或偏空。

## 待辦（依優先順序）

1. 執行法人與融資回補（見「剛完成」一節的步驟）。
2. 處理 24 個 failed 任務、約 105 個 pending 任務，以及 10 列「有成交量但收盤為 NULL」的資料。
3. 決定是否付費取得分點資料；若要，先設計只存訊號股的容量方案。
4. 若統計有區分力，再加「偏多／偏空／無明顯偏向」判斷，並附樣本數；沒有區分力就不要顯示。
5. 後端 `/api/prices`、`/api/chips` 已無畫面使用，可決定是否刪除。
6. 長期：Phase 3 機率模型與回測、Phase 4 報告（見 `docs/PRD.md`）。

## 約定

- 畫面文字只有「股票」與「隔日沖」用英文（stock、Overnight），其他盡量中文。
- 只做能判斷隔日沖與隔天偏多偏空的事，不做多餘的事。
- 不自動 commit 或 push；bug 只記錄不修（`docs/KNOWN_ISSUES.md`）。
- 不讀取或輸出 `.env`、金鑰、token。
- 統計只描述歷史，不當作預測或買賣建議。

## 最近 commit（quant-overnight）

`60442a4` 訊號篩選與隔日統計、移除 Stock 頁 → `fd48127` 中文標籤 → `8a816b7` 排行與分點頁 → `a86c048` secrets scan 排除 → `e9b0f65` Tailwind 重做。

## 工作紀錄

### 2026-12-11（記錄於 2026-12-11 18:39）

- 資料庫：套用 0001 資料表、0002 default privileges、0003 訊號函式，並實測權限（anon／authenticated 無權限、service_role 可用）。
- 畫面：用 Tailwind 重做；加入排行、分點（空狀態）、Overnight、模型（空狀態）分頁與載入效果；移除 Stock 頁；文字規則改為只有「股票」與「隔日沖」用英文。
- 部署：處理 Netlify secrets scan 誤報（排除登入密碼變數）。
- 訊號：實作 `signal_rows`／`signal_stats`，發現歷史籌碼欄位全為 NULL、價量訊號無區分力。
- 資料來源：探測 4 個官方端點並驗證欄位；查 FinMind 分點價格（Sponsor 每月 NT$999），決定先不付費。
- 匯入：完成法人與融資匯入程式與 13 個新測試，commit `6aeee70`，實際回補 2026-12-09、12-10 並驗證；全量回補約 1,224 個任務尚待執行。
- 下一步：跑完回補 → 重算統計 → 視區分力決定是否顯示偏多偏空。

### 2026-12-12（記錄於 2026-12-12 00:09）

- 回補：在 `quant-overnight` 啟動 `node scripts/backfill.mjs --from 2024-07-09 --to 2026-12-11 --all`（背景執行）。記錄時累計 100 個任務，90 完成、10 略過、0 失敗，未被限流。約 1,240 個任務，預估還需約 1 小時。
- 評估：新增 `docs/OVERNIGHT_EVAL_PLAN.md`，在看結果前先定好 3 個假設、樣本內外切分與通過標準（|z| ≥ 2.39、差距 ≥ 5 個百分點、兩段都通過）。查詢尚未實際執行。
- 查證：待辦中「收盤為 NULL」的列，對應 `KNOWN_ISSUES.md` 第 16 項（極小量成交無收盤價），`signal_rows` 已排除，不處理。逐列確認時查詢逾時（無索引、全表掃描），未重試。
- 下一步：回補完成 → 檢查籌碼欄位非 NULL 比例 → 依評估計畫跑樣本內、樣本外 → 結果記入此文件。

### 2026-12-12 後半（記錄於 2026-12-12 00:50）

- 清理：移除沒人使用的 `/api/prices`、`/api/chips`（`quant-overnight` `a0c1d31`）、更新 README（`acdf273`），測試 64 個全過。
- 分點資料：驗證富邦 eBroker（DJ）免費頁面可用，細節與限制見 `docs/DATA_SOURCES.md`。個股頁提供買超前 15、賣超前 15 分點；主力買賣超排行 ＝ 前 15 買超合計減前 15 賣超合計。種子分點名單定案 10 個，找不到的不收。第一輪探索（2 組 T→T+1）種子 24.7% 對照 18.9%，z≈1.7，未達門檻，樣本太小不能下結論。
- 評估工具：新增 migration 0004 `quant.overnight_eval(from, to)` 與 `scripts/overnight-eval.mjs`（`def116a`）。0004 已由使用者在 SQL Editor 套用並驗證；僅 `service_role` 可執行，MCP 因非 `service_role` 無法呼叫。已用短區間試跑確認查詢可執行，結果不作判斷。
- 回補進度：完成 653／待處理 544／執行中 23／略過 48／失敗 0。
- 待辦：回補完成後先檢查籌碼欄位非 NULL 比例，再用預設切分正式評估；把 `.mcp.json` 的 `supabase-quant` 加回 `read_only=true`（需重啟，等回補完成後）；每日分點排程待名單驗證有用後再決定。
