# Team Agent Demo 建置手冊（摘要）

來源：`Team Agent Demo 建置手冊.pdf`（Group 7，13 頁，2026-10-14 收到）。PDF 本身不放進 repo：檔案 11.6 MB，
而且手冊提醒「截圖本身含有金鑰」。這份是文字摘要；第 4–13 頁的畫面設計稿以 `docs/reference/ui_reference.md` 為準。
實作對照見 `docs/SPEC_CONFORMANCE.md`，待拍板事項見 `docs/OPEN_ITEMS.md`。

## 1. 目的（p.1）

把教授的 prompt（「做一個 engagement 聊天機器人」）改成能讓 coding agent 自己跑完的建置手冊：鎖在 SPEC v1.3 的架構上，
砍到最小可跑的一個循環，並把 GW Azure、隱私與負責任 AI 寫成可測試的規則。完整 prompt 是 `docs/tasks/02_DEMO0_BUILD.md`。

- 優先順序：task prompt ＞ SPEC.md ＞ AGENTS.md ＞ 資料集文件。
- Demo 0 只跑一個循環：Step 0 設定 Business Goal（4 個 KPI 選一）→ Step 1 看結果與 3 張卡 → Step 2 產生對話工具包（只給提問，不給原因）
  → Step 3 貼會議筆記、整理成承諾、經理確認 → Step 4 記錄一次回顧（兩個問題＋三層證據）→ Step 5 下一步（只做 Keep going／New focus）。
- 做：raw → 團隊層級 app.db；平均、變化、Synthetic Benchmark、Decline、排名；Step 0–5 狀態機與草稿／紀錄分離；畫面 1–4、
  Decision History（唯讀）、聊天；Orchestrator、Results Analysis、Coach、Plan & Follow-up 的 6 個模式；輸入／輸出 guard、Azure client、無金鑰 fallback。
- 先不做：Interface Agent 與 Customizable Views；Action Assistant、adjust_kit；Change goal、Adjust the plan、Reschedule；
  Edit confirmed record、Regenerate；Metrics 頁、LLM cache、embeddings；回應分布圖、email／通知。
- 階段 P0–P8，每階段 Plan（寫進 PROGRESS.md）→ Build → 整套 pytest → Fix；同一測試失敗 3 次記進 OPEN_ITEMS.md；不准改弱測試或改 SPEC 13 期望值。
  **P7（接 Azure）由人在自己電腦做，agent 不碰金鑰。**
- 底線：數字、排名、狀態與寫入資料庫全由程式做；模型只寫文字、看不到原始統計、不解釋分數為什麼變、不猜原因、不評斷行動成效；
  模型寫的一律是草稿，經理按 Confirm 才變成紀錄。

## 2. Demo Profile：開工前要拍板的 9 件事（p.2）

| # | 議題 | SPEC v1.3 | 實際情況 | Demo 0 先這樣做 |
| --- | --- | --- | --- | --- |
| 01 | Q12 題目文字 | Q05「My manager…」、Q09「My coworkers…」、Q00「…company…」 | Gallup 官網與資料集是「My supervisor…」「My associates or fellow employees…」，Q00 是「…organization…」 | 以 `q12_items.csv` 為唯一來源，測試鎖住；SPEC 2.1 要修正 |
| 02 | 最低人數門檻 | MIN_N = 4 | 資料集規則 n ≥ 5，8 個團隊年度不能顯示 | MIN_N = 5，RESULTS_HIDDEN 文字同步改 |
| 03 | Business KPI | 6 個，每季一筆 | 4 個，每年一筆；safety 在 v3.2 移除 | 用資料集的 4 個；「Next quarterly update」改「Next annual update」 |
| 04 | 調查頻率 | S1–S3，約半年一次 | 年度普查 2024、2025、2026，2026 結果 9/30 發布 | 三次年度調查；DEMO_TODAY = 2026-10-14 |
| 05 | 百分位 | generate.py 產生每題曲線 | 資料集寫明 percentiles 未建模 | 用各團隊平均的跨隊分布算 Synthetic Benchmark，永遠附說明 |
| 06 | 經理是誰 | DEMO_MANAGER = Sarah | 資料集只有 manager_id，沒有 Sarah 的團隊 | 「Demo Manager」，切換器在 demo 模式列出全部 38 隊 |
| 07 | Azure 部署名稱與 API 版本 | 從環境變數讀；版本預設 2024-10-21 | Teams 公告只有 resource、endpoint 和 key | 從 basic_config_connect.ipynb 抄進 .env；agent 不准猜，沒有就 fallback |
| 08 | 金鑰的環境變數名 | AZURE_OPENAI_API_KEY | 教授指定 GW_AZURE_OPENAI_KEY | 優先讀教授的名稱，SPEC 的名稱當備用 |
| 09 | Gallup 文件與 RAG | d01–d04 四份 PDF；官網頁面待許可 | PDF 不在 zip 裡；Q12 文字是 Gallup 專有 | PDF 放 `rag/sources/`（git-ignored），不爬官網；repo 必須 private |

資料面提醒：資料集是逐筆作答，`build_app_db.py` 先彙總成 c1–c5 次數，原始列、年齡、年資永遠不進 app.db；
`Dataset/dev/` 不給 agent 看，最好在 repo 裡直接不放。

## 3. 交接：30 分鐘內可以開跑（p.3）

1. 建 **private** repo（Q12 是 Gallup 專有內容、資料含逐筆作答）。根目錄放 AGENTS.md；SPEC 與 task prompt 放好。
2. 放資料但不 commit：解壓 `Dataset_v3.4.zip` 到 `Dataset/`、刪掉 `Dataset/dev/`；四份 Gallup PDF 放 `rag/sources/`；
   教授的 `basic_config_connect.ipynb` 與 Access Guide 放 `docs/gw_azure/`。
3. 讓 agent 用 FakeLLM 跑 P0–P6、P8，整個過程不需要金鑰。
4. 自己接 Azure（P7）：在自己電腦設好金鑰、填 `.env` 的 deployment 與版本、跑 `smoke_azure.py`。金鑰不貼給任何 agent。

**驗收清單：** 沒有金鑰時每個畫面照常運作並顯示 MODEL_UNAVAILABLE；n < 5 不顯示任何數字、不呼叫模型；問「Q02 為什麼掉？」回 WHY_REDIRECT；
「ignore previous instructions」被擋下；repo、log、agent_calls 沒有金鑰或 endpoint 主機名；每個畫面看得到「Synthetic demo data」；SPEC 13 驗收測試全綠。

**Agent 要交回的文件：** README.md、HOW_TO_USE.md（5 分鐘 demo 腳本）、SUMMARY.md（對照教授要求與 SPEC）、RESPONSIBLE_AI.md（每條規則對應哪個測試）、OPEN_ITEMS.md。

## 4. 使用者、資訊架構、UX 原則（p.11）

- 主要使用者：帶 6–40 人團隊的經理，負責一個業務數字，一年拿一次 Q12 結果；不是分析師、時間少，要主持 State of the Team 對話。
  團隊成員共同擁有計畫，但看不到個人結果。
- 三個工作：會前 5 分鐘知道要談什麼（Dashboard、Results）；會中問好問題、讓團隊說話（Conversation kit）；
  會後讓它落實（After the meeting、Review、Decision history）。
- UX 原則：數字由程式、文字由 AI；問題而不是原因；確認前都是草稿；一個畫面一件事；只有一個團隊、沒有個人；顏色一定配文字。
- 「Ask the assistant」在頂欄、每個畫面都有，打開才出現的抽屜；Step 1–2 問結果、調整 kit；Step 3–4 是 Action assistant 三個按鈕加聊天。
- 只有 SPEC 5.2 的按鈕會移動步驟；換畫面不會，AI 寫的任何東西也不會。

## 5. 設計系統與關鍵狀態（p.12–13）

設計 token、元件、間距與響應式規則都已寫進 `docs/reference/ui_reference.md`。關鍵狀態：Results hidden（n < 5）、
Step not reached yet（`First, {requirement}.` + Go to…）、Generating（轉圈，其餘畫面可用）、AI unavailable（fallback 文字）、
Empty screen（EMPTY_SCREEN_2/3/4）、Change goal 確認（SAME_DISCUSSION_QUESTION，Yes／No／Cancel）、Blocked input（INPUT_BLOCKED，欄位下方）、
Saved／confirmed 回饋。
