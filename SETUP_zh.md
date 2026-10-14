# 給組員的設定說明（人看的，Codex 不用讀）

## 這包是什麼

一個可以直接用 VS Code 打開的專案資料夾。Codex 一打開就會自動讀根目錄的 `AGENTS.md`（操作手冊），再依照 `docs/tasks/` 裡的任務檔做事。

| 檔案 | 用途 |
| --- | --- |
| `AGENTS.md` | Codex 的操作手冊：做什麼、規則、資料隱私、Azure 設定 |
| `docs/tasks/01_UI_MOCKUP.md` | 任務一：先做可點的介面雛形（不用 AI、不用金鑰） |
| `docs/tasks/02_DEMO0_BUILD.md` | 任務二：真正的 Demo 0 |
| `docs/reference/PROFESSOR_MATERIALS.md` | 教授資料的重點整理（Azure、Codex、課綱評分、Case、Gallup） |
| `docs/reference/ui_reference.md` | 畫布上設計稿的文字版，讓 Codex 照著做 |
| `docs/reference/originals/` | 教授原始檔（不會進 Git） |
| `rag/sources/` | 四份 Gallup PDF（不會進 Git） |
| `Dataset/` | 資料集 v3.4，已拿掉 `dev/`（不會進 Git） |
| `codex-config/config.toml` | 已填好 Group 7 的 Codex 設定 |

## 第一次設定（Mac）

1. **補上 SPEC.md**：從 Claude 的 Gallup 專案下載 `spec/SPEC.md`，放到 `docs/SPEC.md`。（任務一不需要，任務二需要。）
2. **建 private GitHub repo**，把這個資料夾推上去。`.gitignore` 已經排除資料、PDF 和金鑰。
3. **安裝 Codex**（教授的 Basic Installation）：
   ```bash
   xcode-select --install
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.4/install.sh | bash
   nvm install node
   npm i -g @openai/codex
   ```
4. **放 Codex 設定**：
   ```bash
   mkdir -p ~/.codex
   cp codex-config/config.toml ~/.codex/config.toml
   ```
5. **設定金鑰**（只在終端機，不要存進任何檔案）：
   ```bash
   export GW_AZURE_OPENAI_KEY="從 Teams 私訊複製的金鑰"
   ```
   每開一個新終端機都要再設一次。
6. **Python 環境**：
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   ```

## 開始用 Codex

在 VS Code 打開這個資料夾，打開終端機（Ctrl + `），確認已 export 金鑰，輸入 `codex`，然後貼：

- 先做介面：`Read AGENTS.md, then do docs/tasks/01_UI_MOCKUP.md.`
- 再做真的 app：`Read AGENTS.md, then do docs/tasks/02_DEMO0_BUILD.md.`

教授也提到可以用 VS Code 的 Codex 擴充套件連自己的 ChatGPT 訂閱。用擴充套件的話一樣在對話框貼上面兩句。

## 跑起來

```bash
pip install -r mockup/requirements.txt && streamlit run mockup/app.py   # 任務一做完後
pip install -r requirements.txt
python data/build_app_db.py && pytest -q && streamlit run app/main.py   # 任務二做完後
```

## 注意

- 金鑰不貼進程式、notebook、`.env`、設定檔或 commit；也不要貼給組外的人或工具。
- Codex 問要不要執行指令時，看一下再允許。卡住時叫它打開 `docs/PROGRESS.md` 和 `docs/OPEN_ITEMS.md`。
- 401/403 或看起來能連到別組資源時，停下來告訴教授。
