"""LLM cache (SPEC 10). Not in Demo 0 (docs/tasks/02_DEMO0_BUILD.md section 3).

When built: only card_rationales, generate_kit, adjust_kit, extract_notes, plan_check_text,
review_summary, screen_action; key = sha256(agent|mode|prompt_version|deployment|canonical JSON
of inputs); only guard-passing outputs are cached; Regenerate bypasses it.
"""
