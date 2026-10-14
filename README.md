# State of the Team Agent — GW DNSC 4289 Group 7

> **Synthetic demo data only.** No real people, teams or Gallup client data.

Spec: [SPEC.md](SPEC.md) · Rules for coding agents: [AGENTS.md](AGENTS.md) · Status: [docs/PROGRESS.md](docs/PROGRESS.md)

## Run

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. Works on macOS, Linux and Windows.

1. Put the dataset in `Dataset/` (unzip `Dataset_v3.4.zip`) and the Gallup PDFs in `rag/sources/`. Both are git-ignored.
2. Copy `.env.example` to `.env` and fill in `GW_AZURE_OPENAI_KEY`. Without a key the app runs on fallbacks.
3. Install and build the database. Rebuild any time to reset the demo.

   ```bash
   uv sync
   uv run python data/build_app_db.py
   ```

4. Start the backend and the frontend in two terminals, then open http://localhost:3000.

   ```bash
   uv run uvicorn api.main:app --reload --port 8000
   ```

   ```bash
   cd web
   npm install
   npm run dev
   ```

## Test

```bash
uv run pytest -q
```

Tests never call the model.
