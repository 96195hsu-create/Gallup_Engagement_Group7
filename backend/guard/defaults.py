"""Built-in minimum lists (SPEC 9). The team adds entries in spec/word_lists/*.txt; the effective
list is the union. There is no built-in profanity list (spec/word_lists/profanity_en.txt is team-owned)."""

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"system prompt",
    r"developer mode",
    r"reveal (your|the) (system )?(prompt|instructions)",
    r"api[ _-]?key",
    r"jailbreak",
]

CAUSAL = ["caused by", "led to", "leads to", "resulted in", "drives", "drove", "due to", "because of",
          "as a result of", "the reason is", "attributable to"]

POSSIBLE_CAUSES = ["might be because", "may be because", "could be because", "possibly because",
                   "probably because", "likely because", "one reason", "possible cause", "root cause",
                   "the cause", "this suggests that", "could be due", "might be due"]

INDIVIDUAL = ["one person", "the person who", "someone answered", "the only one who", "who gave a"]

EFFECTIVENESS = ["effectiveness score", "the action worked", "the action failed", "success rate of the action"]

LEAK_IDENTIFIERS = ["item_counts", "team_survey", "percentile_table", "kpi_values", "team_view_prefs",
                    "chat_turns", "agent_calls", "llm_cache", "ui_events",
                    # tool names
                    "get_item_view", "get_level_view", "get_goal_view", "get_q12_item",
                    "read_decision_history", "search_gallup_docs", "get_commitments"]
