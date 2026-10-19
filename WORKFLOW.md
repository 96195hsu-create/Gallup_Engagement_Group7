# How we work

The one place that says how a change gets from an idea into the app. If you only read one file, read this one.

You change the app by changing a **document**. A coding agent turns that into tests and code. A teammate reviews.
You never edit tests or code yourself.

![How a change gets into the app](docs/diagrams/workflow.svg)

## Who does what

| who | does | never does |
| --- | --- | --- |
| You (any teammate) | edits documents and prompts, writes the task file, reviews pull requests | edits tests or code |
| Coding agent (Codex, Claude Code) | writes the tests, changes the code, runs the checks, opens the pull request | changes a document's meaning, merges its own pull request |
| Reviewer (another teammate) | checks the pull request against the document | approves when a check is red |
| CI (GitHub) | runs every check again on the pull request | — |

## Before you start

Everything you edit is in **`spec/`**; you never need to open another folder. Get the latest version first: in VS Code,
Source Control → `…` → Pull.

## 1 · Find the document

![Which document to change](docs/diagrams/which-document.svg)

## 2 · Edit it

- Write in English. Say what the app should do, not how to code it.
- Q12 item text is never reworded, anywhere.
- In a prompt file: keep the first line `version: N` and raise N by one; everything below it is sent to the AI as is.
  The "Must not" section is ours to write. The AI never writes numbers: it writes placeholders like `{{Q02.mean}}`.
- Fixed chat replies, notices and errors live in `spec/SPEC/06_messages.md` (section 6.3). Change the wording there.

## 3 · Write a task file

Copy `spec/tasks/TEMPLATE.md` to `spec/tasks/NN_short_name.md` (next free number). Fill in two things: what a manager
will see or get, and which documents you changed. Leave the agent's section empty.

## 4–6 · Hand it to the coding agent

Open your coding agent in this folder and send exactly:

> Read AGENTS.md, then do spec/tasks/NN_short_name.md

It writes the tests first, changes the code until they pass, runs **Check before release** (backend tests, frontend
typecheck and lint) and opens a pull request. You do not need to follow how.

## 7–9 · Review and release

The reviewer opens the pull request on GitHub and checks:

- [ ] CI is green (every check passed).
- [ ] The change does what the document says; nothing else changed.
- [ ] To see it: VS Code → Terminal → Run Build Task (**Start app**), then http://localhost:3000.

Approve and **Merge**. `main` is the current version. Tell the team in the group chat.

## Examples

| you want | 1 · document | 2 · what you write | 3 · task file says |
| --- | --- | --- | --- |
| Clearer text on the "Set goal" card | `spec/ui_reference.md` | the new wording under "Screen specifics" | "Step 1 card shows the new wording" |
| A friendlier "not enough responses" notice | `spec/SPEC/06_messages.md` | the new sentence for `RESULTS_HIDDEN` | "teams under 5 responses see the new sentence" |
| Shorter "why" text on the three cards | `spec/prompts/results_analysis/card_rationales.md` | "one sentence per card", version +1 | "each card's why is one sentence" |
| Review date default of 45 days | `spec/OPEN_ITEMS.md` | decision: 45 days | "first review date defaults to meeting + 45 days" |

## Where everything else is

Where the system prompt, RAG, SQL, model and agents are: [README.md, "Where is …?"](README.md#where-is-). What each file in `spec/` decides: [spec/README.md](spec/README.md). Map of the other documents: [docs/README.md](docs/README.md). How the app works inside: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Where each prompt runs: [spec/prompts/README.md](spec/prompts/README.md). Rules the coding agent follows:
`AGENTS.md` (you do not need it).
