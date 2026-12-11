# Taiwan Stock Quant Research

台灣股票量化研究專案的共同入口，集中管理研究方向、資料資產、資料來源與可重用策略，避免不同研究專案重複蒐集資料或重複開發。

## 專案目標

- 盤點既有台股資料與相關專案，建立可重用的資料資產索引。
- 記錄資料來源、欄位、更新頻率、涵蓋期間與品質限制。
- 將研究策略與驗證流程文件化，讓後續研究能共用基礎設施。
- 以可重現、可驗證的方式進行研究，避免只憑單次回測結果下結論。

## 文件導覽

| 文件 | 用途 |
|---|---|
| [docs/PRD.md](docs/PRD.md) | **原始需求**與資料可行性驗證 |
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | 專案目的、範圍、原則與執行階段 |
| [PROJECT_INDEX.md](PROJECT_INDEX.md) | 相關 Repo／子專案總索引 |
| [docs/DATA_ASSETS.md](docs/DATA_ASSETS.md) | 既有資料資產盤點 |
| [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) | 外部資料來源與使用規範 |
| [docs/REUSE_STRATEGY.md](docs/REUSE_STRATEGY.md) | 資料與程式碼重用策略 |
| [docs/FUTURE_ROADMAP.md](docs/FUTURE_ROADMAP.md) | 後續研究及開發路線圖 |
| [Supabase 資料盤點操作手冊](Supabase_資料盤點操作手冊.md) | 唯讀 SQL 盤點步驟 |
| [docs/DATA_GAP_RECOMMENDATION.md](docs/DATA_GAP_RECOMMENDATION.md) | 是否需要補資料的建議 |
| [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) | 已知問題紀錄（只記錄，不一定修） |

## 目前階段

**Phase 0 — 規劃與資料盤點**

目前先建立文件與盤點既有資料，不進行策略開發、不修改既有正式資料庫，也不變更其他 Repo。完成資料涵蓋期間與品質確認後，再決定下一步。

## 核心原則

1. 先盤點、再新增：已有資料先重用，不重複蒐集。
2. 研究與交易分離：研究結果不直接等於交易訊號。
3. 可重現：記錄資料版本、參數、期間及程式版本。
4. 防止資料洩漏：特徵只能使用當時已知資訊。
5. 納入成本：回測需考慮手續費、交易稅、滑價及流動性。
6. 保留來源：重要資料與結論都應能追溯來源。
