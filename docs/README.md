# docs/

Everything written about the project. The spec itself is `SPEC.md` at the repo root.

```mermaid
flowchart LR
    subgraph A["Read first"]
        direction TB
        spec["SPEC.md (root)<br/>the rules of the app"] ~~~ arch["ARCHITECTURE.md<br/>how the app works"]
    end
    subgraph B["Change the app"]
        direction TB
        tasks["tasks/<br/>what to build next"] ~~~ ui["reference/ui_reference.md<br/>how screens look"] ~~~ design["design/<br/>every screen as images"]
    end
    subgraph C["Background"]
        direction TB
        ref["reference/<br/>build manual, instructor facts"] ~~~ data["data/<br/>how the data is cleaned"]
    end
    subgraph R["Records"]
        direction TB
        log["log/<br/>progress, changes,<br/>open questions"]
    end
    A ~~~ B ~~~ C ~~~ R

    classDef main fill:#E8F5EE,stroke:#2E7D57,stroke-width:1.5px,color:#14301F
    classDef doc fill:#F4F5F7,stroke:#9AA3AF,color:#1F2933
    classDef rec fill:#FFF7E6,stroke:#C98A12,color:#4A3305
    class spec,arch,tasks,ui,design main
    class ref,data doc
    class log rec
    style A fill:#FAFBFC,stroke:#D5DAE1
    style B fill:#F6FBF8,stroke:#B9DCC6
    style C fill:#FAFBFC,stroke:#D5DAE1
    style R fill:#FFFCF5,stroke:#EBD3A0
```

| file | what it is |
| --- | --- |
| `ARCHITECTURE.md` | Why this stack, and how one request flows through it |
| `tasks/` | Task files the team hands to coding agents (highest source of truth) |
| `reference/` | Documents we received: instructor facts, the team's build manual and UI reference, original AGENTS, setup notes |
| `design/` | Screen designs exported from the team canvas |
| `data/` | Data-layer design (cleaned layer v1.0) |
| `log/` | Living project records: plan, progress, changelog, open questions, SPEC conformance |
