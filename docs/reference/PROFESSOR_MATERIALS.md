# Instructor materials: facts for the build

Summary of what the instructor provided (DNSC 4289/6317, Fall 2026, Group 7). This is context for coding agents; the build rules are in `AGENTS.md`, `docs/SPEC.md` and `docs/tasks/`. Originals stay outside Git (see `.gitignore`).

## 1. GW Azure AI Foundry Student Sandbox Access Guide

- **Resource.** Each group has an isolated Azure OpenAI resource. **Group 7: `gw-sb-07`**, endpoint `https://gw-sb-07.openai.azure.com/`. Use only this resource; never test another group's endpoint. Report unexpected access to the instructor.
- **Key.** Environment variable `GW_AZURE_OPENAI_KEY`. Not in notebooks, source files, configuration files or Git commits.
- **Deployments.**
  - Chat / reasoning: `gpt-5.4` (flagship), `gpt-5.4-mini` (faster, lower cost), `gpt-5.4-nano`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5-pro` (Responses API only).
  - Embeddings: `text-embedding-3-small` (1536 dims).
- **API versions.**
  - Chat Completions `2024-12-01-preview` (uses `max_completion_tokens`).
  - Responses API `2025-03-01-preview` (uses `max_output_tokens`).
- The instructor's chatbot, RAG, LLM-as-judge and Text-to-SQL examples use the Responses API.
- **Output tokens.** GPT-5 models use output tokens for internal reasoning. Keep the example limit (1600). If no visible text comes back, wait briefly and rerun; do not lower the limit.
- **Rate limits.** HTTP 429: wait and retry with backoff.
- Python pattern from the guide:

```python
import os
from openai import AzureOpenAI
RESOURCE = "gw-sb-07"
ENDPOINT = f"https://{RESOURCE}.openai.azure.com/"
client = AzureOpenAI(azure_endpoint=ENDPOINT,
                     api_key=os.environ["GW_AZURE_OPENAI_KEY"],
                     api_version="2025-03-01-preview")
r = client.responses.create(model="gpt-5.4-mini", input="...",
                            max_output_tokens=1600, reasoning={"effort": "minimal"})
print(r.output_text)
```

- Example repository: https://github.com/jphall663/GWU_LLM_examples (basic configuration and connection, benchmarking, chatbots, sentence embeddings, LLM-as-judge, RAG, Text2SQL).

## 2. Codex setup (Basic Installation + config.toml)

- **Codex CLI.** Install Node with nvm, then `npm i -g @openai/codex`. On Mac, install Developer Tools and use brew. The Codex VS Code extension can instead be connected to a ChatGPT subscription.
- **GW-provided Codex** runs on the group's Azure resource.
  - Set `~/.codex/config.toml`: `model = "gpt-5.4"`, provider `azure`, `base_url = "https://gw-sb-07.openai.azure.com/openai/v1"`, `env_key = "GW_AZURE_OPENAI_KEY"`, `wire_api = "responses"`.
  - Then `export GW_AZURE_OPENAI_KEY="..."` and run `codex`.

## 3. Syllabus (DNSC 4289 Capstone in Business Analytics)

- **Assignment.** Teams build an **AI system prototype that performs data analysis in a business context**, using standard AI tools under $50/month and GW-provided AI tools. It is assessed by judges and faculty in a live demo.
- **Final written deliverable** (presentation and/or poster):
  - executive summary;
  - problem understanding;
  - methodology (data analysed, techniques);
  - results / recommendations;
  - next steps;
  - **risk considerations**;
  - appendices with code.
- **Judge criteria:**
  - **Communication**: problem, objectives, constraints, design trade-offs.
  - **Visualization**: appropriate, easy to understand.
  - **Analysis**: justify techniques, pros and cons, explain every statistic; "appropriate use of tools — e.g., RAG for document retrieval; agentic tools/skills for analytical/numeric tasks".
  - **Functionality**: what it does vs. the plan, generalizability, business and technical value, user satisfaction; chatbot / agent / live demo.
  - **Project-specific**.
- **Grading:** final deliverables 15%, judge evaluation and ranking 45%, attendance 10%, peer evaluation 30%.
- **AI use:** GW- and instructor-approved tools and data only; students remain 100% responsible for submitted content.

## 4. Case study deck (Engagement_Performance_Case_Study.pptx)

- **Scenario.** Consult an engagement steering committee; a skeptical leader asks how an engagement theme affects a business problem.
- **Business problems:** rising voluntary turnover; safety incidents; declining customer satisfaction; falling productivity or quality; chronic absenteeism / understaffing; stalled revenue.
- **Dummy business metrics** (this year / last year):

  | metric | this year | last year |
  | --- | --- | --- |
  | voluntary turnover | 34% | 41% |
  | absenteeism | 6.8% | 9.1% |
  | safety incidents per 100 employees | 4.2 | 5.9 |
  | CSAT | 78 | 71 |
  | defect rate | 3.1% | 4.4% |
  | productivity index | 104 | 97 |

  The app uses the eight KPIs in SPEC 2.2. The dataset v3.4 has four of them; the other four are being added.
- **Gallup meta-analysis figures.** The deck has real Gallup 2024 Q12 meta-analysis figures (top vs bottom quartile, median % differences). They may be cited **only with that source**, in presentation material. The app does not use them to predict anything.
- **Scorecard.** The engagement scorecard (step 2) is an image in the deck. SPEC 13's case scorecard fixture is the team's transcription of it.

## 5. Gallup PDFs (`rag/sources/`, SPEC docs d01–d04)

- **`01_Gallup_Employee_Engagement_Hierarchy.pdf`**: the four levels and their questions. The item text the app uses comes from the dataset item file (`q12_items.csv`; Q05 "My supervisor…", Q09 "My associates or fellow employees…", Q00 "…organization…"), not from this PDF.
- **`02_Interpreting_Your_Engagement_Results.pdf`**: GrandMean; strength = the highest item relative to Gallup's database, opportunities = the two lowest; focus on Q01–Q06; look at the "4s"; discuss results with the team.
- **`03_State_of_the_Team_Conversation_Outline.pdf`**, in four steps:
  1. identify a team performance goal;
  2. analyze Q12 results;
  3. select the item and actions;
  4. review and recalibrate (regular 5–10 minute check-ins).
- **`04_Five_Signs_of_an_Effective_Team_Conversation.pdf`**, five signs:
  - curiosity;
  - everyone involved, and the team speaks more than the manager;
  - the team creates goals and a clear plan (who does what by when);
  - the team takes ownership and actions are distributed to all members (the basis for the plan check's `manager_heavy` flag);
  - the focus is a better work environment, not the score.
- All are © Gallup, course use only. Never commit them or paste long passages into public material.

## 6. Engaging Workplace AI & Analytics Summary (instructor handout)

- **Highest-priority use cases:**
  - Engagement Insights Copilot;
  - State-of-the-Team Copilot (questions before the meeting, notes → action plan after);
  - Engagement-to-Performance Analytics.
- **Closed loop:** Measure → Diagnose → Discuss → Act → Monitor → Learn. "Data should inform the conversation, not replace it."
- **Safeguards:** team-level analytics, minimum reporting thresholds, transparent data use, human review.
- **High-risk practices:** covert sentiment surveillance, individual engagement scores, unreviewed flight-risk labels.
- The handout labels its AI applications as inferred opportunities, not sponsor requirements. Do not present them as sponsor requirements.
