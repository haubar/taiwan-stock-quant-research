# 種子分點回測腳本（2026-12-12）

對應 `docs/BRANCH_BACKTEST_PLAN.md`。資料與快取在暫存目錄，不寫資料庫。

1. `make_list.mjs`：用 `quant.signal_rows` 產生取樣日與候選股日 `candidates.json`（路徑寫死為當時的 `quant-overnight`，需要金鑰環境變數）。
2. `fetch.py`：逐筆抓富邦個股頁，每頁驗證 15＋15 家與差額，結果追加到 `cache.jsonl`，可中斷續跑。**同一時間只能有一個程序**（曾經同時跑兩個造成重複寫入與進度誤報）。
3. `retry.py`：重試逾時的頁面（暫時性錯誤）。
4. `analyze.py`：依預先登記的標準計算 H4～H7；`--counts-only` 只印樣本數。同一個鍵有多筆紀錄時以最後一筆為準。
