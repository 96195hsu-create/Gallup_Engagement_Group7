# Cleaned 層設計 v1.0（定案）

Oct 14, 2026 · @Jessie

> 全部為合成資料（synthetic），僅供 demo 使用。本文件合併「Cleaned Layer 設計與清理守則 v0.1」與「Star Schema 與 SQL 概念 v0.2」，兩份舊文件保留當討論紀錄。

## 定案摘要

**所有設計決定都已定案；只剩「n 的算法」要等 Gallup 確認、benchmark 在評測階段再定。**

| # | 決定 | 定案內容 |
| --- | --- | --- |
| 1 | 分析表命名 | 用 `dim_`、`fact_`、`agg_`，不用 `mart_` |
| 2 | 部門欄位 | 保留 `survey_responses.department`（填答當時的部門），但分析一律用 `dim_team` 的部門 |
| 3 | 年齡／年資區間 | 留在 `fact_survey_response`，只在團隊層級彙總使用，絕不進 agent 資料庫 |
| 4 | 資料庫數量 | cleaned 表與 dim／fact／agg 表放同一個 `engagement_clean.sqlite`；agent 另有專用資料庫 |
| 5 | `dim_team.is_current` | 加；代表「團隊在抽取日還存在」。目前 38 隊都是 1 |
| 6 | t 年 × t+1 年配對表 | 建 `agg_team_engagement_outcomes`；沒有隔年資料的列保留，隔年欄位為 NULL |
| 7 | GrandMean | 放；只用一種定義：12 題平均再平均（每題權重相同） |
| 8 | n < 5 的團隊 | 留在 cleaned 層，用 `is_reportable` 標記；agent 資料庫只放 `is_reportable = 1` |
| 9 | `employees.department` | 拿掉；部門從 `team_id` → `teams` → `departments` 取得 |
| 10 | 文件 | 開這份新文件；舊的兩份保留當紀錄 |
| 11 | 清理流程給誰 | 完整的 Python + SQL 流程，完整包和團隊包都給；標準答案只留在完整包的 `dev/` |

**沿用 v0.2 的定案：** 不做 `dim_date`；`overall_satisfaction` 放在 `fact_survey_response`，不算進 12 題；`dim_team` 只存抽取日的狀態，經理歷史留在 `manager_assignments`。

## 分層與流程

**資料只往下一層走，不回頭改上一層；raw 永遠不動，agent 只讀最後一層。**

| 層 | 放在哪裡 | 內容 | 誰可以讀 |
| --- | --- | --- | --- |
| raw | `data/*.csv`、`data/engagement_raw.sqlite` | v3.4 原始匯出（有日期格式混用、名稱大小寫不一），唯讀 | 組員 |
| cleaned | `cleaned/engagement_clean.sqlite` | 和 raw 同名的 14 張表，值已修正、加上嚴格規則 | 組員 |
| star + agg | 同一個 `engagement_clean.sqlite` | `dim_*`、`fact_*`（分析用的星形表）與 `agg_*`（算好的團隊彙總） | 組員 |
| agent | `cleaned/agent_readonly.sqlite` | 只有團隊層級、`is_reportable = 1` 的內容 | agent（唯一可讀的資料庫） |

**流程：** Python 讀 raw 並修值 → SQL 用嚴格 schema 建 cleaned 表 → SQL 算 dim／fact／agg → SQL 複製允許的內容到 agent 資料庫 → 檢查程式全部通過才算完成。一個指令跑完，重跑結果相同。

## 清理步驟與規則

**依順序做 6 步；只修「已知且有唯一答案」的問題，遇到不認得的值就停下來報錯，不猜。**

1. **讀取：** raw CSV 全部當文字讀（`dtype=str, keep_default_na=False`），避免 `4` 變 `4.0`、空白變 NaN。
2. **修日期：** 5 個欄位轉成 ISO `YYYY-MM-DD`（`created_at` 是 `YYYY-MM-DD HH:MM:SS`）。只接受 `YYYY-MM-DD`、`YYYY/MM/DD`、`MM/DD/YYYY`（月在前），其他格式 → 停。
3. **修名稱：** `department`、`owner` 不分大小寫對照標準清單（部門以 `departments.department_name` 為準，負責人為五種角色），對不到 → 停。不用 `.title()`。
4. **轉型別：** Q01–Q12、人數、年份是整數；比率與分數是小數；編號（`response_id`、`team_id` 等）永遠是文字；空白 → NULL。
5. **整理結構：** 拿掉 `employees.department`；其他欄位不改名。
6. **驗證：** 載入嚴格 schema，列數和 raw 相同、外鍵全部成立、規則全過，並寫清理紀錄。

**只有 5 張表會改變，其餘 9 張原樣複製（只轉型別）：**

| 表 | 改什麼 | v3.4 預期筆數 |
| --- | --- | --- |
| `employees` | `termination_date` 轉 ISO；拿掉 `department` | 日期 152、名稱 206（拿掉前先檢查） |
| `survey_responses` | `department` 改成標準寫法 | 名稱 295 |
| `management_actions` | `due_date`、`created_at` 轉 ISO；`owner` 改成標準寫法 | 日期 15 + 15、名稱 8 |
| `action_followups` | `followup_date` 轉 ISO | 日期 21 |
| `decision_history` | `decision_date` 轉 ISO | 日期 19 |

**清理紀錄合計應為 731 筆（日期 222、名稱 509）**；數字不對就是漏改或多改。`_dataset_metadata` 加一列記錄清理日期與版本。

**cleaned 層加上的嚴格規則：**

- 所有日期都是 ISO（`date(x) = x`）。
- `owner` 只能是五種角色之一；問卷的 `department` 必須是同一間公司的部門。
- 到期日晚於建立日；追蹤日晚於建立日，且行動不是 planned。
- 依擷取日：過期的行動不能是 planned，未到期的不能是 complete。
- 離職年不早於到職年；決策連到的行動是同一隊、同一題、同一天。

**不做的事：** 不刪列、不補值（partial 問卷的空題、沒有客戶的 CX 空白都是正確的）、不修正分數、不重算 raw 已有的欄位（例如 `turnover_rate`）。

## Star schema

**4 張 fact 共用 4 個 dim；問卷和員工之間沒有任何 key，也不能造一個。**

&#91;embedded content: star schema v1.0 · 4 張 fact、4 個 dim，標出 PK / FK\]

中間是 fact，左右是 dim；`fact_survey_answer`（一份問卷 × 一題）是大部分分析的起點。

| 表 | 一列代表 | key | 主要欄位 | v3.4 列數 |
| --- | --- | --- | --- | --- |
| `dim_team` | 一隊 | PK `team_id` | 隊名、部門、部門類型、區域、`organization_id`、`is_current` | 38 |
| `dim_survey_period` | 一間公司 × 一次年度調查 | PK `organization_id` + `survey_period` | `survey_year`、填寫期、公布日 | 3 |
| `dim_q12_item` | 一題 | PK `item_id` | 題目標籤、Gallup 階層、階層排序 | 12 |
| `dim_action` | 一項改善行動 | PK `action_id`；FK `team_id`、`item_id` | 類型、負責人、狀態、建立日、到期日 | 100（含 22 項沒有追蹤的） |
| `fact_survey_response` | 一份問卷 | PK `response_id`；FK `team_id`、`survey_period` | 狀態、`overall_satisfaction`、`department_at_survey`、`age_band`、`tenure_band` | 3,691 |
| `fact_survey_answer` | 一份問卷 × 一題 | PK `response_id` + `item_id`；FK `team_id`、`survey_period` | `score` 1–5（空題不建列） | 43,346 |
| `fact_team_period` | 一隊 × 一年 | PK `team_id` + `survey_period` | 受邀、回覆人數、回覆率、CX、離職率、缺勤、品質、離職人數、`is_reportable` | 114 |
| `fact_action_followup` | 一次追蹤 | PK `followup_id`；FK `action_id` | 追蹤日、成效、`qualitative_feedback`、baseline／comparison 期、`score_delta` | 138 |

**五個 join 規則：**

1. `survey_period` 一律連同 `dim_team.organization_id` 一起 join，不能只用 `survey_period`。
2. `fact_team_period` 用 LEFT JOIN 建，缺少的業績留 NULL，不讓團隊消失；除法用 `NULLIF(x, 0)`。
3. 部門分析一律用 `dim_team` 的部門；`department_at_survey` 只用來檢查。
4. 年齡、年資只在 `fact_survey_response`（一份問卷一列），不複製到 12 題的列。
5. 每次 JOIN 後檢查列數沒有變多。

**`is_current` 的定義：** 團隊在抽取日（2026-10-09）還存在就是 1。目前 raw 沒有解散日期，38 隊全部是 1；之後若加上解散的團隊，就是 0，但它的歷史問卷仍然保留。

## agg 彙總表

**agg 表從 dim／fact 算出來，存成「表」而不是 view：同一版資料大家拿到同一組數字。n < 5 的團隊也留著，用 `is_reportable` 標記。**

| agg 表 | 一列代表 | 主要欄位 | 怎麼算 | v3.4 列數 |
| --- | --- | --- | --- | --- |
| `agg_team_item_means` | 一隊 × 一年 × 一題 | `item_mean`、`item_answers`、`n_respondents`、`is_reportable` | 該題有作答者的平均（空題跳過） | 1,368（可顯示 1,272） |
| `agg_team_hierarchy_means` | 一隊 × 一年 × 一個階層 | `hierarchy_level`（Basic Needs、Individual、Teamwork、Growth、GrandMean）、`level_mean`、`is_reportable` | 該階層各題平均再平均；GrandMean = 12 題平均再平均 | 570（可顯示 530） |
| `agg_team_engagement_outcomes` | 一隊 × 一年（t） | t 年 GrandMean、t+1 年 CX／離職率／缺勤／品質、`is_reportable` | 用 `survey_year + 1` 配對同一隊的下一年；沒有下一年 → NULL | 114（2026 年的 38 列隔年欄位為 NULL） |
| `agg_team_composition` | 一隊 × 一個類別 | 年齡／年資／工作型態、`headcount` | 少於 5 人的類別為空白，並做連帶隱藏 | 447 |

**三個一定要一致的定義（只寫一次，其他地方都引用）：**

- 題目平均 = 同一隊 × 同一年 × 同一題的 `AVG(score)`，空題跳過。
- 階層分數與 GrandMean = 題目平均再平均，每題權重相同；`overall_satisfaction` 永遠不算進去。
- n = `survey_participation.response_count`；`is_reportable` = n ≥ 5。

**`fact_action_followup` 的 `score_delta`：** baseline = 行動建立時最新已公布的調查；comparison = 追蹤時最新已公布的調查；兩次都 n ≥ 5 才算差值，否則 NULL。

## Agent 專用資料庫與隱私規則

**agent 只拿到 `agent_readonly.sqlite`：只有團隊層級、n ≥ 5 的內容；raw 和 cleaned 資料庫都不給 agent。**

| agent 資料庫的表 | 來源 |
| --- | --- |
| `team_item_means` | `agg_team_item_means`，只留 `is_reportable = 1`，拿掉 `item_answers` |
| `team_hierarchy_means` | `agg_team_hierarchy_means`，只留 `is_reportable = 1` |
| `team_engagement_outcomes` | `agg_team_engagement_outcomes`，只留 `is_reportable = 1` |
| `team_composition` | `agg_team_composition`（已做小於 5 人隱藏） |
| `team_directory` | `dim_team` + 目前人數（在職 + 留停），不含 `manager_id` |
| `team_periods` | `fact_team_period`（受邀、回覆、業績、離職人數） |
| `action_followups` | `fact_action_followup` + `dim_action`（含 `qualitative_feedback`，那是主管寫的） |
| `organizations`、`departments`、`survey_periods`、`q12_items`、`decision_history`、`action_library` | cleaned 表原樣複製 |

**絕對不能進 agent 資料庫：** `employees`、`manager_assignments`、`teams.manager_id`、`survey_responses`、`fact_survey_response`、`fact_survey_answer`、`is_reportable = 0` 的平均、`_dataset_metadata`。

**隱私規則（每一層都適用）：**

- n = 團隊回覆人數；n < 5 的團隊年度不顯示任何結果。
- 只做團隊層級：不提供部門層級結果（可以相減還原小團隊），也不做團隊 × 年齡等交叉。README 要記錄這件事和原因。
- 員工資料是背景：只以團隊彙總提供；不能拿個人資料做因果分析或結論，輸出也不能有個人層級資訊（例如寫「人員變動大」，不寫哪位經理哪天離職）。
- 問卷資料絕不和 `employees` join；沒有 key，也不能用年齡／年資拼出一個。
- 小於 5 人的人數類別要隱藏，並做連帶隱藏。

**產生後要檢查：** agent 資料庫沒有 `employee_id`、`manager_id`、`response_id`、`age_band`、`tenure_band` 欄位；所有分數表的最小 n ≥ 5。

## Python + SQL 檔案、守則與自動檢查

**Python 修值、SQL 建表與計算；`python cleaning/run_all.py` 一個指令跑完。完整包和團隊包都放同一套流程。**

| 檔案 | 內容 |
| --- | --- |
| `cleaning/01_clean.py` | 讀 raw、修日期與名稱、轉型別，輸出乾淨 CSV 與 `cleaning_log.csv` |
| `cleaning/02_clean_schema.sql` | cleaned 層的嚴格 schema（從 `target_schema.sql` 改） |
| `cleaning/03_star.sql` | 所有 `dim_`、`fact_` 表 |
| `cleaning/04_agg.sql` | 所有 `agg_` 表 |
| `cleaning/05_agent_extract.sql` | 建 agent 專用資料庫 |
| `cleaning/checks.py` | 所有驗證，任一項失敗就停 |
| `cleaning/run_all.py` | 先刪掉舊的輸出，依序跑 01–05，最後跑檢查 |

**守則：**

1. raw 唯讀：程式不寫入 `data/`，輸出都寫到 `cleaned/`。
2. 可重跑：不用人工步驟、不用 Excel 手改。
3. 不確定就停：不用 `errors='coerce'`（會把錯誤變空白）。
4. 日期存成 ISO 文字；月在前，不用 `dayfirst`。
5. 名稱用標準清單對照；編號永遠是文字。
6. 每個 SQLite 連線先跑 `PRAGMA foreign_keys = ON`。
7. 表與欄位全小寫、底線分隔；不改 raw 已有的欄位名稱。
8. 程式輸出與測試印出的範例都不能有個別問卷或員工。
9. 每個輸出資料庫都寫入 "SYNTHETIC – demo only"。

**`checks.py` 的驗證清單：**

- 每張 cleaned 表列數和 raw 相同；`foreign_key_check` 是空的；嚴格規則全過。
- 清理紀錄合計 731 筆（日期 222、名稱 509）。
- dim／fact／agg 列數符合上面兩個表的預期數字。
- agent 資料庫沒有個人欄位，最小 n ≥ 5。
- 組長另外用完整包的 `dev/fixtures/clean_reference/` 對答案；檢查程式本身不讀標準答案，所以團隊包也能跑。

**叫 AI 寫程式時：** 把「Star Schema 與 SQL 概念 v0.2」裡的 AI coding 說明貼給它；說明會在寫流程時一併更新成這份文件的定案版。

## 
