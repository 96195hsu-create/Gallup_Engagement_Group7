# Changelog: team documents and what changed in the code

Each entry: which team document changed, what it decided, and how the repo follows it. Newest first.
The full SPEC map is `docs/log/SPEC_CONFORMANCE.md`; open questions are in `docs/log/OPEN_ITEMS.md`.
Paths in older entries are from the layout of their date; `AGENTS.md` ("Repository layout") maps them.

## 2026-11-17 · Clearer results, fewer small notes (user request)

The user found step 1 hard to read: the main points did not stand out, the percentile labels ("94th High") added
noise, and the long statements on the cards did not invite reading. Colour stays as the warning signal; size,
weight, contrast and space now show what matters first.

| change | where |
| --- | --- |
| percentile pills removed from step 1, Survey overview and Score record's summary; the Score record keeps its "Percentiles (Synthetic Benchmark)" view; `BandPill` and `splitPercentile` deleted | `app/results`, `app/overview`, `app/scores`, `components/ui.tsx`, `lib/format.ts` |
| item cards (user chose option A of three): white card with a colour bar on the left, green for the strength and amber for an opportunity (new tokens `--opp-fg`, `--opp-bar`), so red stays for a real drop; the Q12 statement is the main text at reading size; the score and its change chip; no bold; the plain "why" line removed (it is in "How were these three picked?") | `app/results`, `app/globals.css`, `components/ui.tsx` (`ChangeChip drop`) |
| "Show all 12 items": one line per item (id, name, score, change chip like the cards); level names as headings with a heavy rule; the three picks get a colour bar and a light tint in their card colour (no words), while their number pill stays plain | `app/results` |
| every change chip in traffic-light colours (shades picked for contrast): green up, amber no change, light red down, solid red for a decline flag; no "drop" word. Business results follow the same lights. Q item pills are white with a thin outline, never grey | `components/ui.tsx`, `components/charts.tsx`, `lib/format.ts`, `app/globals.css` (`--drop-bar`), `app/scores`, `app/results` |
| where you are is shown without words: "Do this now", "Now", "Done" and "Your next step" tags removed; the current task has a green number with a halo, a green frame and a softly pulsing dot (`NowDot`, still under reduced motion); done tasks a check and a quieter title; screen readers still hear the state | `components/ui.tsx`, `app/page.tsx`, `components/Sidebar.tsx`, `app/history` |
| this cycle's three items keep step 1's colours and type on later pages (green strength, amber opportunity); each page keeps its own layout: Home's glance pills, the "This cycle's items" strip, step 2's topic cards (ticked card framed in its role colour), step 5's focus-item buttons, and the item pills on steps 6, 7 and the cycle summary (`useItemRoles`, `QPill role`) | `lib/roles.ts`, `components/ui.tsx`, `components/linked.tsx`, `app/page.tsx`, `app/kit`, `app/meeting`, `app/track`, `app/review`, `app/summary` |
| step 2 keeps its three parts and side tabs but says less (user chose "keep the structure, cut the words"): the explaining lines under titles and inside rows are gone; side tabs show a count badge; "Regenerate all" and "Regenerate this part" are a circular-arrow icon button; the regenerate tick boxes appear when you point at a row; questions and Gallup lines are larger, a question's item pill and source in small text on its top line (no coloured tags); part 3 rows are titles with an "optional" mark | `app/kit` |
| step 2 "What should the meeting cover?": a larger title with the instruction in small quiet text beside it, after an amber dot ("Select one or two opportunities") instead of a grey line; each topic card's hint ("Start with what works." …) shows as a tooltip on hover or keyboard focus, marked by an "i" in the corner | `app/kit` |
| the assistant's suggested questions: a "Questions for Step n · page" label, then one full-width button per question (no sideways scrolling); more space around the message box, which sits higher; the message box hint names what fits the page ("Ask about planning the team meeting…" on step 2) | `components/AssistantDrawer.tsx` |
| the assistant's header line (SPEC 6.4 `ASK_HEADER`, "About this team only…") is no longer shown (user request 2026-11-17); the message stays in SPEC 6.4 | `components/AssistantDrawer.tsx` |
| the assistant: larger text everywhere (header, messages, suggestions, input), drawer 440 px; answers are easy to scan (prompt `orchestrator/chat` v8: a one-line answer, up to 4 "- " points with the key words marked, one next step), drawn as a list with highlighted key words; the "Go to" button is a real button and can jump to a part of a page (`request_handoff` `place`: business goal, three items, still open, commitment statuses, reminders, review statuses, team's answers, evidence, review summary), which flashes a green frame on arrival | `components/AssistantDrawer.tsx`, `app/globals.css`, `spec/prompts/orchestrator/chat.md`, `backend/tools/chat_tools.py`, `backend/core/chat_service.py` |
| small grey notes that repeated the page or explained the obvious removed on steps 1, 2, 3, 4, 5, 6, 7, Home, Survey overview and Decision history; SPEC 6.4 fixed notes stay | step pages, `app/page.tsx`, `app/overview`, `app/history` |
| step 2 "Questions to ask" and "For you, before": a strip with an icon says who each list is for (green, a group: ask the team in the meeting; dashed grey, one person: for you alone, the team doesn’t see these); questions are grouped under the survey item's statement with a plain Q pill, so "Q04" reads as the survey item; a question that only repeats the item statement is not shown (tab counts match); no amber here; the picker button reads "Pick the ones to ask · N picked" | `frontend/app/kit/page.tsx` |
| step 2 "Check the kit": choosing a row to regenerate is a round ↻ toggle at the right end of each row, always shown (filled when chosen), instead of a checkbox, so it never looks like ticking a question to ask | `frontend/app/kit/page.tsx` |
| step 2 "Questions to ask": tick a question to ask right on its card (also the team's questions); the "Pick the ones to ask" panel is gone, "N to ask" with "Change the order" opens the old list only to reorder | `frontend/app/kit/page.tsx` |
| meeting question list: a kit line that only repeats the Q12 item ("Q04 In the last seven days, ...") is not a question and is left out, so the count matches the cards | `backend/core/question_list.py`, `backend/tests/test_question_list.py` |
| the source label for a question or idea with no Gallup passage is "Written by the app" (was "Project-authored", which managers did not understand; user decision) | `frontend/app/kit/page.tsx`, SPEC 6.6, 7, 15, `docs/USER_GUIDE.md` |
| kit question quality: the Coach drops any question that only repeats a Q12 statement (the model copied one from a passage); `generate_kit` prompt v12 asks that no two questions ask the same thing. Tried and dropped (user decision after four real-model runs): asking for one question per opportunity tied to the business goal, which came out either implying cause or forced ("When people are coming in to work, ..."); the goal stays in the agenda's opening part | `backend/agents/coach.py`, `backend/core/dispatch.py`, `spec/prompts/coach/generate_kit.md`, `backend/tests/test_coach.py`, `backend/tests/test_prompt_set.py` |
| step 2: the separate "Change the order" list (a second copy of the same questions) removed; each question is ticked to ask and, once ticked, moved up or down on its own card in "Questions to ask", "Questions from the team" and "Last time" (a follow-up gets its tick box there); `QuestionPicker` deleted | `frontend/app/kit/page.tsx`, `frontend/components/QuestionList.tsx` |
| step 2 "Agenda" as a timeline to scan (user request, after another AI's review): first one line on what the meeting ends with ("By the end: a few team actions on" the ticked Q pills, "for" the goal); then each part on a rail (a dot per part, joined by a line), the minutes small and grey on the left, the title alone and semibold; the purpose opens in place on a click (chevron). Cards, a green time chip and a share-of-time bar were tried before and undone. "Gallup guidance": one card per line, the survey item ("Q04") and the business goal highlighted, the source ("Gallup · title, p. n") a quiet grey chip under it; grouping by document was tried and undone (user did not like it) (a first try with three different looks was undone: it read as three kinds of thing); the goal framing line gets its own Regenerate button: `regenerate_kit_part` accepts part `goal_framing` (whole line only, no indexes) | `frontend/app/kit/page.tsx`, `backend/core/dispatch.py`, `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py` |
| step 2 "Agenda": each part has a quiet grey tag under its title saying what it is for: Open, Discuss, Reflect or Plan. The Coach writes it as a new agenda field `kind` (`open`, `discuss`, `reflect`, `plan`; default `discuss` so a kit saved before reads); the template agenda sets it; regenerating one agenda part takes its new `kind` with the new words. Prompts `coach/generate_kit` v6 and `coach/adjust_kit` v3 (the eval set should be rerun for the new versions). A kit made before this shows no tags until its agenda is regenerated | `backend/agents/schemas.py`, `backend/agents/coach.py`, `backend/core/dispatch.py`, `spec/prompts/coach/generate_kit.md`, `spec/prompts/coach/adjust_kit.md`, `frontend/app/kit/page.tsx`, `frontend/lib/api.ts`, tests |
| step 2 "Agenda": more space between the parts; on the right of each part ↑ ↓ move it (new action `move_agenda_part`: code swaps two parts and writes a new kit version, `kit_source` kept, no model call) and a "⋯" menu holds "Regenerate this part" and "Choose to regenerate with others" | `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py`, `backend/tests/test_state_machine.py`, `frontend/app/kit/page.tsx` |
| step 2 part 3 "Get ready" opens with "Your meeting", the whole meeting to check at the end: the date and length, "Before, for you alone" (the self-reflection questions), then each agenda part on the rail with the questions ticked to ask placed under it (the part that names the question's survey item, else the first "Discuss" part, else the longest); "Change in the kit" goes back to the kit. "Show on screen" follows the same order (each part, then its questions). Print kit is unchanged | `frontend/app/kit/page.tsx` |
| step 2 "Check the kit": ↻ at the top of a part opens pick mode: a tick box on every row (agenda parts, questions, guidance lines including the goal line), "Regenerate N" redoes the ticked ones, "All" the whole part, "Cancel" leaves; the per-row ↻ buttons and the agenda's "⋯" menu are gone (agenda rows keep ↑ ↓). The Agenda tab stands apart from the other tabs (white with an outline, a rule under it): it is the schedule, the others are what goes into it | `frontend/app/kit/page.tsx` |
| "tick" removed from every screen: "select" instead (step 2 pick mode, empty states, step 4 "select the ones to bring", step 5 "First select 1 to 3 items", the AI-link note, the step 2 preview); SPEC 6.4 requirement text for `opportunities_ticked` now reads "select one or two opportunities to talk about" (same meaning; message and test updated in the same change) | `frontend/app/kit/page.tsx`, `frontend/app/input/page.tsx`, `frontend/app/meeting/page.tsx`, `frontend/components/previews.tsx`, `backend/core/messages.py`, `spec/SPEC/06_messages.md`, `backend/tests/test_state_machine.py` |
| step 2 "Agenda": the two arrow columns (↑ ↓) became one drag handle per part: drag it to a new place (a line shows where it lands), or focus it and press the up or down arrow key. `move_agenda_part` now takes `{index, to}` (any place, one new kit version) instead of `{index, direction}` | `frontend/app/kit/page.tsx`, `backend/core/state_machine.py`, `backend/tests/test_kit_regenerate.py` |
| the meeting's question list: every question starts selected (was: the first three AI questions), and a question new to the list (after Regenerate) comes in selected; one the manager took out stays out. Everything after it (Part 3 "Your meeting", Show on screen, step 5) follows the saved list. Prompts `coach/generate_kit` v7 and `coach/adjust_kit` v4 ask for at least three team questions per ticked item and never the Q12 statement as a question (a kit had four lines, two of them only the item statements, so two questions showed). The eval set should be rerun for the new versions | `backend/core/question_list.py`, `backend/tests/test_question_list.py`, `spec/prompts/coach/generate_kit.md`, `spec/prompts/coach/adjust_kit.md`, `backend/tests/test_prompt_set.py` |
| step 2: questions have no checkbox any more (the user found two kinds of checkbox on one page confusing): every question shown is asked in the meeting; × (on hover or focus) takes one out, and the ones taken out wait folded at the bottom of their tab as "Removed (n)" with Put back. Same for the team's questions and last time's follow-ups. The "N to ask" count and the question ↑ ↓ are gone (Part 3 orders questions by the agenda). Checkboxes now appear only in pick mode, to regenerate. The tab count leaves out removed questions | `frontend/app/kit/page.tsx` |
| step 2: while the AI creates the kit or regenerates a part, a light layer covers the whole app ("Creating the kit…" / "Regenerating…") and the rest of the page is inert, so topics, length and links cannot change half-way (user request); it goes when the answer is back | `frontend/components/BusyScreen.tsx` (new), `frontend/components/README.md`, `frontend/app/kit/page.tsx` |
| step 2: an empty part says why, so it never looks like missing data (user request). "For you, before": a chosen topic that is not manager-driven gets its heading and "No prep needed. This topic depends on the whole team, not mostly on you, so it is talked through in the meeting." "Last time": with nothing to show, "First time on {topics}" and why; its tab shows no "0" | `frontend/app/kit/page.tsx` |
| step 2 part 3: "Get ready for the meeting" is first again (the part's task); "Your meeting" sits under it, compact: "Before, for you alone" folded with its count, then one line per agenda part (minutes, title, "N questions"), a click opens that part's questions (user: the full run-sheet took over the page) | `frontend/app/kit/page.tsx` |
| steps 3 and 4: the bottom bar always has "Back to step 2" (not "kit": the step is named by its number, like "Go to step 5") (also when the step is read-only, which had no bar), to `/kit?part=3`, which opens step 2 on "Get ready" where steps 3 and 4 start (user got stuck on step 4 with only "Go to step 5") | `frontend/app/invite/page.tsx`, `frontend/app/input/page.tsx`, `frontend/app/kit/page.tsx` |
| step 4 (and the team check in step 7, same component): one main action instead of four equal buttons. The answer count first and large ("0 answers so far", then open / closes / reminder small); "Send to the team" with one "Copy message for Teams or Slack" in the card's usual outline style, with a copy icon (a big dark button was tried and undone: too loud); the link small with "Copy link" as a text link; "See the form as the team sees it ↗" and "Demo: add 5 sample answers" as quiet text links | `frontend/components/ShareLink.tsx`, `frontend/app/input/page.tsx` |
| "Send to the team" (step 4 form, step 7 team check): the link first, in a white field with "Copy link" inside it; then two ways to send it: "Copy message for Teams or Slack" and "Draft an email" (opens the manager's own email app with subject and message filled in, as step 3; nothing is sent from the app). `ShareLink` takes a `subject` | `frontend/components/ShareLink.tsx`, `frontend/app/input/page.tsx`, `frontend/app/review/page.tsx` |
| step 4 "What the team said": "Where to start" and "Questions" each under a heavy-ruled heading with more space between; the top vote's bar green, the others grey; each question a card, those asked by more than one person first with a "N people asked" pill; adding: once the selection differs from what is in the meeting, the "Questions" heading row shows on its right "N selected" (semibold) · Cancel and "+ Add to the meeting" (or "Update the meeting"), light-green and a little larger than a plain outline button but not filled, in place of the group link (a full-width green strip was tried and undone: too loud); "Group into themes" became the quiet link "Group by theme (AI)" (a reading aid, not an action on the meeting); the tag reads "In the meeting"; the bar line reads "N team questions in the meeting" | `frontend/app/input/page.tsx` |
| step 4 "What the team said": each part says which form question it shows (the user could not see why the two were together): "Which topic to start with" with "The team's vote: most chose {item}" (no name on a tie), and "Questions the team wants to raise (N)" with "Select the ones to bring into the meeting. The ones more people asked come first." | `frontend/app/input/page.tsx` |
| step 4: "Group by topic (AI)" puts each team question under the meeting topic it is about (the topics the team voted on), so the vote and the questions read together: topic groups first, most votes first, each with its Q pill and "N votes"; everything else under "Other questions" (the AI makes no groups of its own: user, 2026-11-17; code keeps only topic groups, and an older grouping without topics shows as one plain list). The vote's leading topic has a light-green row and its name in semibold; topic group headings are larger. `FormTheme` gains `item_id` (a meeting topic or null; the guard rejects any other item); benchmark C's step 4 check reads "form questions grouped by the meeting's topics" (the grouping ran and every group is a topic); code names a topic group by the item's short name, never the model's words. Prompt `coach/form_themes` v2 (the eval set should be rerun for it) | `backend/agents/schemas.py`, `backend/agents/coach.py`, `backend/core/team_input.py`, `backend/tests/test_team_input.py`, `backend/scripts/benchmark_c.py`, `spec/prompts/coach/form_themes.md`, `frontend/app/input/page.tsx`, `frontend/lib/api.ts` |
| step 4: once the team's answers show (enough people replied), "Open the team's form" is one line ("N answers · Open · closes …") with "Share again" that opens the sharing part on a click; before that it stays as it was (user: it matters mostly at the start) | `frontend/app/input/page.tsx` |
| steps 3 and 4 branch off "Get ready" in step 2, so they never jump on to step 5 (user): "Go to step 5" and "Skip to step 5" are gone; step 4's filled button is "Done, back to step 2" once the form is open; step 3 after sending has "Gather input" and "Done, back to step 2"; before sending, "Back to step 2" and "Send from my email app" | `frontend/app/input/page.tsx`, `frontend/app/invite/page.tsx` |
| step 4 "What the team said", smart defaults and one confirm (user, after another AI's review): "Which topic to start with" is a set of radio cards (name, bar, "N votes"), the team's pick selected by default with "★ Team's pick"; the two questions most people asked start selected ("We selected the 2 questions most people asked. Keep them, or change the selection."); the bar's one button "Add to the meeting (N)" adds the questions, moves the chosen topic's agenda part to the place of the first topic part (new action `set_start_topic`: code only, a new kit version, nothing when already there or when no part names it) and goes back to "Get ready"; "You can come back and change this later". Q pills hidden on this page; whole question cards are clickable, vertically centred, the focus ring on the card. No time estimate is shown (no data for it) | `frontend/app/input/page.tsx`, `backend/core/team_input.py`, `backend/core/state_machine.py`, `backend/core/messages.py`, `backend/tests/test_team_input.py`, `backend/tests/test_state_machine.py` |
| app frame, from another AI's review (user asked): the sidebar folds to a thin rail with a button by the logo ("Hide the menu" / "Show the menu", kept in this browser); the demo date and "Synthetic demo data" moved from the sidebar foot into an account menu on the signed-in name (with Sign out); step 2 part 3's bar reads "Next, hold the meeting with your team" and "Meeting held? Record it"; the assistant's suggested questions fold with an arrow, and the input sits on white under a rule. Not changed: sidebar (already 240 px) and assistant (already up to 440 px) widths, which the review misread from a scaled screenshot; no "lock the agenda" state (not in the SPEC flow; for the team to decide) | `frontend/components/Sidebar.tsx`, `frontend/components/TopBar.tsx`, `frontend/components/AssistantDrawer.tsx`, `frontend/lib/local.ts`, `frontend/app/kit/page.tsx` |
| step 2 "Check the kit", from another AI's review (user asked): a tab gets a green check once opened (the one on screen counts; since the page loaded), so it is clear what is left to check; source labels drop the file number and the second "Gallup" ("Gallup · Employee Engagement Hierarchy, p. 2"). Not done: rewriting Gallup quotes as action tips (it would present the model's advice as Gallup's; AGENTS: never invent Gallup content, the kit asks questions) and "+ Add to agenda" on quotes and questions (agenda parts are timed; ticked questions already sit under their part in "Your meeting") | `frontend/app/kit/page.tsx` |
| step 2 "Get ready": each item ticks itself when done and the page is where one comes back to (user request): "Pick the meeting date" is done once a date is picked; "Print or show the kit" once Print kit or Show on screen is used; the ticks are kept in this browser per team, so steps 3 and 4 and back keep them; sending the invitation returns to "Get ready" (after the email app and the calendar file open). "Take notes in the meeting" removed (it belongs to the meeting, not to getting ready) | `frontend/app/kit/page.tsx`, `frontend/app/invite/page.tsx`, `frontend/lib/local.ts` |
| assistant: suggested questions never repeat one already asked in the conversation, and the last answer's own "next questions" come first (up to 4 in all; the block hides when none are left). Prompt `orchestrator/chat` v9 asks for a closing "Next questions:" block (2–3 lines starting "? ", based on the question, the answer and the step); code checks the whole answer as before, then takes the block out of the text (`split_follow_ups`: only short lines ending in "?", at most 3) and returns `follow_ups`. The eval set should be rerun for v9. Step 3 before sending: the green bar button is "Back to step 2", "Send from my email app" is the plain one (user) | `backend/agents/orchestrator.py`, `backend/core/chat_service.py`, `backend/tests/test_orchestrator.py`, `backend/tests/test_chat_output.py`, `backend/tests/test_api_flow.py`, `spec/prompts/orchestrator/chat.md`, `frontend/components/AssistantDrawer.tsx`, `frontend/lib/api.ts`, `frontend/app/invite/page.tsx` |
| assistant panel on smaller screens (user: things overlapped once the screen was smaller): from 1280 px wide the open panel takes its own room (the page column, its bar included, moves left), so nothing hides under it; below that it is a layer over a dimmed page, and a click on the dimmed page closes it | `frontend/components/Shell.tsx`, `frontend/components/AssistantDrawer.tsx` |
| layout by screen width (user: crowded, text too large on a laptop): below 1536 px the base type is one step smaller (14 px; spacing and card sizes follow, being in rem), the page and its bar have narrower side margins (24 px instead of 40), the assistant is 400 px wide (440 from 1536), and while it is open the menu folds to its rail ("Show the menu" opens it again); from 1536 px everything is as before. Below 1280 px the assistant stays a layer over a dimmed page | `frontend/app/globals.css`, `frontend/components/Shell.tsx`, `frontend/components/Sidebar.tsx`, `frontend/components/AssistantDrawer.tsx`, `frontend/components/TopBar.tsx`, `frontend/components/ui.tsx` |
| step 2 "Get ready", sharing the kit (user: the printout was ugly, and one should choose before saving): "Share the kit: a PDF, or on screen" with "Preview & save PDF" (a preview dialog first; "Save as PDF or print" opens the browser's own dialog, no new dependency) and "Present". The handout is redesigned like "Your meeting": a header strip (team, meeting date, length, goal, topics), "Before the meeting, for you alone", the agenda on a rail with each part's tag and its asked questions, Gallup guidance with short sources; on paper only the handout prints (it no longer prints the page under it). "Present" is redesigned: a progress bar, each part's minutes, tag and "Part n of N", question slides named by their part, "Next: …" at the foot. Both open straight under <body>, so the page's bar can no longer sit over them. Sidebar: steps 3 and 4 are indented sub-items under "Plan the meeting" with no number and no "Optional" chip (user) | `frontend/app/kit/page.tsx`, `frontend/app/globals.css`, `frontend/components/Sidebar.tsx` |
| step 5: "Questions for the meeting" starts folded as one quiet line ("N of M asked", and on the right "Tick them off and jot answers during the meeting"), so the page's task (notes, then commitments) leads (user: it sat in the middle and took the page); a quote from the notes that carries its own quotation marks shows one pair only | `frontend/app/meeting/page.tsx` |
| step 5 "Check what the AI pulled out" (user: noisy, the points did not stand out): "Key points" and "What the team said" under heavy-ruled headings; each key point is content (a green bar, normal size) that edits in place (the field shows on hover or focus, sized to its text); the team's words are serif pull quotes with a bar; "AI suggestion" lines are grey with a small tag; "These words may be names" is a light line with the names as tags. The names list leaves out plural weekdays, common meeting-notes words and words the notes also use in lower case (`clean_possible_names`, also applied when an earlier draft is shown); a real name stays | `frontend/app/meeting/page.tsx`, `backend/agents/plan_followup.py`, `backend/api/views.py`, `backend/tests/test_eval_low.py` |
| writing helpers (Grammarly) are turned off on the whole app (`data-gramm`, `data-gramm_editor`, `data-enable-grammarly` on <body> and on every text area): their dots and underlines cluttered the key points, and notes and answers can hold colleagues' names, which must not be sent to an outside service (user, 2026-11-22) | `frontend/app/layout.tsx`, `frontend/app/meeting/page.tsx`, `frontend/app/review/page.tsx`, `frontend/app/invite/page.tsx` |
| step 5: the AI's suggestions fold into one grey line "AI suggestions · N" (labelled once; the ideas as a plain list when opened), instead of a tag on every line (user: still distracting); it sits under the names check, which is the thing to act on | `frontend/app/meeting/page.tsx` |
| step 5 "These words may be names" can be acted on (user: where and what to check?): each name has "Replace" (puts "Team member" in its place in the notes, key points, quotes and commitments, then saves the draft) and × ("Not a name"); "Replace all with “Team member”" does every name at once; a handled name leaves the list, and the saved draft keeps only the ones still to check | `frontend/app/meeting/page.tsx` |
| step 5 names check shows where each name is (user: where is the original?): each name tag shows how many places it is in ("Marcus · 4"); a click lists them under the tags, each labelled Notes / Key point / Team's words / Commitment, with its sentence and the name highlighted; a place in the notes has "Show in notes", which scrolls to the notes box and selects the word | `frontend/app/meeting/page.tsx` |
| fewer grey sentences on steps 1–7 (user: one should not have to read to know what to do): the subtitle under each step title is gone (the parts and numbered cards say it); step 1's rank rule is an "i" on "overall rank" (hover; kept for screen readers); step 4 drops "The team's pick is selected…", the "We selected…" line and "Themes are an AI draft" (the radio, "★ Team's pick", the selected cards and "Grouped by AI" show it); step 5 drops "Tick them off…", "keeps its progress" and "Default: 30 days…", the AI notes (SPEC 6.4) are an "i" by Organize notes, "Names stay in this app…" is a lock with "Never sent to the AI" (full sentence on hover), "AI draft · quotes are…" is the AI draft tag, and "· word for word" after "What the team said" is gone (the quote marks and serif type show it); shorter: "No prep needed: the whole team talks this one through.", "Enter the reply counts from your calendar.", "No reminders yet: add an owner and a due date.", the editing note and the review summary's privacy line. Kept: fixed SPEC texts, format limits, chart legends, empty states | `frontend/app/results/page.tsx`, `frontend/app/kit/page.tsx`, `frontend/app/invite/page.tsx`, `frontend/app/input/page.tsx`, `frontend/app/meeting/page.tsx`, `frontend/app/track/page.tsx`, `frontend/app/review/page.tsx`, `frontend/app/summary/page.tsx` |
| step 5 commitments (user): "Items to improve this time" starts with the topics picked in step 2 when the draft has none (the manager takes off what is not wanted), and a commitment's Item list has all of this cycle's items: linking one makes it an item to improve (up to 3), so the "First select 1 to 3 items…" notice is gone. AI-suggested commitments: "AI suggestion · N", the SPEC hint and "Accept all" are said once above the table; each suggested row is tinted with small "✓ Accept" and "✕ Remove" | `frontend/app/meeting/page.tsx` |
| commitments read as action plans (user, option B; OPEN_ITEMS #93): each has an action name (2–6 words, the guard rejects more), what we'll do (`text`) and "done when" (only if the notes say it). Prompt `plan_followup/extract_notes` v6 asks for them and never to invent a measure; `CommitmentDraft` gains `name` and `done_when`; `commitments` gains both columns through the app's upgrade (the built database keeps the SPEC 3.1 shape; the upgrade now runs under a lock, so threads opening a new file never race); confirm, the edit reconcile and Postpone keep them, names replaced; steps 6 and 7 show the name, the text and "Done when". Step 5: each commitment is an action card (name, what we'll do, Done when). "Find action ideas from Gallup" now shows the ideas in a panel under the button, by item with their source and "+ Add" (they only sat in each Action field's list, so with no commitment rows nothing showed) | `backend/agents/schemas.py`, `backend/agents/plan_followup.py`, `backend/core/db.py`, `backend/core/state_machine.py`, `backend/api/views.py`, `spec/prompts/plan_followup/extract_notes.md`, `spec/OPEN_ITEMS.md`, tests, `frontend/app/meeting/page.tsx`, `frontend/app/track/page.tsx`, `frontend/app/review/page.tsx`, `frontend/lib/api.ts` |
| step 5 commitments as one calm list decided with dropdowns (user: the cards and amber tags were too busy; dropdowns fit how people decide): one line per commitment, Item ▾ · the action (name bold, text grey, "Done when" small) · Owner ▾ · Due, each chosen on the line, an unchosen one in grey ("Item", "Owner", "Due"); a click on the action opens its words (name, what we'll do, ideas, Done when) under the line, Done closes them; an AI suggestion is a thin amber bar with ✓ and ✕, and the "AI suggestion · N" line above has the same bar; the "Items to improve" pills are one calm style (chosen: light green with a check). The read-first cards with amber tags were tried before and replaced | `frontend/app/meeting/page.tsx` |
| step 5: no ✓ on each commitment and no "Accept all" (user: keep only the review date's Accept): choosing an item, owner or date on a line, or changing its words, accepts an AI-suggested commitment (every commitment needs an item anyway); ✕ shows on hover for every line | `frontend/app/meeting/page.tsx` |
| step 5 action names chosen, not written (user: move the thinking to the system, leave the choice; OPEN_ITEMS #94): "✦ Suggest names" above the commitments (shown while one has no name) asks the Plan & Follow-up agent once for 2 short names per commitment (new mode `action_names`, prompt v1; the guard allows 2–6 words and no numbers; code names it from its first words without the model); a commitment with no name takes the first; in its open line the name is a dropdown of the suggestions with "Write my own…" | `backend/agents/schemas.py`, `backend/agents/plan_followup.py`, `backend/core/dispatch.py`, `backend/core/state_machine.py`, `backend/api/views.py`, `backend/tests/test_action_names.py`, `backend/tests/README.md`, `spec/prompts/plan_followup/action_names.md`, `spec/prompts/plan_followup/README.md`, `spec/OPEN_ITEMS.md`, `frontend/app/meeting/page.tsx`, `frontend/lib/api.ts` |
| step 5 decided by choosing, with defaults (user: no repeated clicks, Gallup ideas as dropdown options, everything preset to review; OPEN_ITEMS #94): "Suggest names" button removed; every commitment has a default name from code (first 4 words), chosen from a Name dropdown or written via "Write my own…"; "Organize notes" also fetches the Gallup ideas in the same click; "+ Add a commitment" is a dropdown of the Gallup ideas by item plus "Write my own…" (the separate ideas panel and "Find action ideas" button are gone; "Get ideas from Gallup" shows only when there are none); "What we'll do" is a dropdown of the notes and Gallup options; item (first item to improve), owner (the manager) and due date (the first review date) are preset on every commitment | `frontend/app/meeting/page.tsx`, `spec/OPEN_ITEMS.md` |
| step 5 defaults checked and the flow made visible (user 2026-11-22): a commitment's default item is the one it came with (AI draft or Gallup idea), else the item to improve whose words it uses, else the first; default due date is the first review date, else 14 days after the meeting; the default name drops a trailing small word; the open commitment is outlined in green with the others faded, each row has a dot (current) or ✓ (checked), and the open panel is tighter with a green Done; numbers only on the four phases: the sidebar step dots and the page pill ("Commit · about 15 min") no longer show step numbers | `frontend/app/meeting/page.tsx`, `frontend/components/Sidebar.tsx`, `frontend/components/ui.tsx` |
| step 5 goal-to-action line removed (user 2026-11-22: "Turnover rate 6.3% → Q05 4.63 (+0.35) → this action" read as if the KPI and the Q12 score were linked, which the data does not show): the open commitment shows its action, name and done-when only | `frontend/app/meeting/page.tsx` |
| numbers only on the four phases (user 2026-11-22): part tabs lose "Part n of m" and their number (✓ done, a dot when open, an empty ring after); task cards lose their number the same way; the bottom bar names the part ("Meeting notes", "Choose topics"…) instead of "Part n of m"; every "step N" in page text, locked-step notes and buttons now names the step ("Go to Read the results", "Back to Plan the meeting"). Kept: the slide counter in Present mode and the numbered question list. Not changed: back-end messages from SPEC 6.4 that still say "step 1/6/7" | `frontend/components/ui.tsx`, `frontend/components/flow.tsx`, `frontend/components/CycleSwitcher.tsx`, `frontend/lib/flow.ts`, `frontend/app/{meeting,kit,results,track,review,input,invite,history,about}/page.tsx` |
| SPEC 6.4 messages name steps instead of numbering them (user 2026-11-22; OPEN_ITEMS #95): EDIT_TRACKING_CONFIRM, FINISH_CYCLE_CONFIRM and CLOSE_CYCLE_CONFIRM say "Review and decide", "Track actions" and "Read the results" | `spec/SPEC/06_messages.md`, `backend/core/messages.py`, `spec/OPEN_ITEMS.md` |
| step 5 open commitment: Name comes first, then Action, then Done when, each with its label in one column (user 2026-11-22) | `frontend/app/meeting/page.tsx` |
| step 5 new owner chosen in place (user 2026-11-22): each Owner dropdown ends with "+ Add a person…", which turns into a name box (Enter adds the person to the team list and makes them the owner; Esc or clicking away cancels); the separate "Add an owner" box and "Add owner" button are gone | `frontend/app/meeting/page.tsx` |
| step 5 no longer stuck on AI suggestions (user 2026-11-22; OPEN_ITEMS #96): Done on an opened commitment accepts it and its AI due date; while suggestions are open the Confirm button reads "Accept all N and confirm" and does both in one click | `frontend/app/meeting/page.tsx`, `spec/OPEN_ITEMS.md` |
| step 5 first review date: its "AI suggestion" tag and Accept sit under the date, a size larger, with Accept as an outlined button (user 2026-11-22) | `frontend/app/meeting/page.tsx` |
| step 5 one Accept for all (user 2026-11-22; OPEN_ITEMS #96): the Accept under the first review date now reads "AI suggestion · N  Accept all" and accepts every open AI suggestion on the page (commitments, their due dates and the review date), so Confirm goes through | `frontend/app/meeting/page.tsx`, `spec/OPEN_ITEMS.md` |
| Track: commitments are one compact list, one line each; late first, done last and faded; a small To do / Doing / Done switch replaces three big buttons; "Mark done" removed (the switch does it), "+2 weeks" sits by the late date; the overdue banner is one quiet line | frontend/app/track/page.tsx |
| Track, whole page: the header shows the ring, "N late" and the review date as one chip (click to move it; the separate Move the review box is gone); the overdue line is gone (the late row and chip show it); Reminders show the next three as date · kind chip · commitment name · Send, with "Show all N"; the two toggles are short; Add to calendar and Copy as message sit in the header; TRACK_NOTE and REMINDERS_NOTE open from a small (i) | frontend/app/track/page.tsx, spec/OPEN_ITEMS.md |
| Track rows, fewer words: each row is the name, days left ("8d", or "2d late" with "+2 wk"), and one coloured status pill (a dropdown: To do / Doing / Done); the full action, done-when, owner and date show on hover; the Q pill and owner show per row only when they differ between rows (otherwise the Q pill sits once in the header); done rows are faded and struck through | frontend/app/track/page.tsx |
| Track, clear next step: each row has normal-size text (name; then a status dot, the status and "due in N days" / "N days late") and one button for the next step: Start (not started), Mark done (in progress or late), +2 weeks (late), Reopen (done); the status dropdown is gone; header chips, calendar and copy buttons, reminder rows and toggles use normal-size text, and Send is a button | frontend/app/track/page.tsx |
| Track, less confusing: the per-row "Start / Mark done" buttons (whose meaning changed per row) are replaced by one status track per row, Not started › In progress › Done, with the current one filled; a late row says "N days late · Give it 2 more weeks"; hover details only on the name. Reminders: two on/off switches in plain sentences ("Remind owners before and after the due date", "Send me a summary every Monday"); "Coming up" rows say when (Today, Tomorrow, Mon Nov 30), what ("Ask The Day-shift Lead is due in 7 days"), who gets it ("To: Demo Manager" / "To: You"), and "Send email" | frontend/app/track/page.tsx |
| Track, due date: "Give it 2 more weeks" (one click, no way back) became "Change the due date", which asks "Move the due date from Nov 20 to Dec 7?" with Move it / Cancel; after it moves, the row says "✓ Due Dec 7 · Undo". `postpone_due` takes an optional `due_date` for that Undo (a new row version, as before) | frontend/app/track/page.tsx, backend/core/state_machine.py, backend/tests/test_ux_loop.py, spec/SPEC/05_workflow.md |
| Weekly summary day: "Send me a weekly summary on [Monday…Sunday]"; new `cycles.summary_weekday` (0 = Monday, added on open by core/db.py); reminders are scheduled on that day; `reminder_settings` takes it | backend/core/db.py, backend/pipeline/app_schema.sql, backend/tools/reminders.py, backend/core/state_machine.py, backend/api/views.py, backend/tests/test_plan_tools.py, backend/tests/test_databases.py, frontend/lib/api.ts, frontend/app/track/page.tsx |
| Review in the Track style: statuses are one list with the same status track (Not started › In progress › Done); the team's votes sit under each name; the shared Q pill sits once in the header; the team check is one line ("Ask the team anonymously · N answers") with its note behind (i); the answers and evidence notes moved behind (i); evidence text is normal size; the summary's AI-draft label and rating show only once there is text. StatusStepper and InfoTip moved to components/ui.tsx | frontend/app/review/page.tsx, frontend/components/ui.tsx, frontend/app/track/page.tsx |
| Track, any new due date: Change the due date offers 1 week, 2 weeks (preselected) and Review day as chips, plus a date field for any other day; the button names the date ("Move to Nov 30"); Undo still sets the old date back. The screen sends `due_date` to `postpone_due` | frontend/app/track/page.tsx |
| Track Reminders as an outbox: "Send today · N" with one line saying the app sends nothing itself and Send email opens the email app with the message written; each of today's rows says who it goes to ("To Demo Manager") and what ("Ask The Day-shift Lead is due in 7 days") with Send email; later reminders fold under "Later · next one tomorrow · N in all" and have no button; the hover box over each row is gone | frontend/app/track/page.tsx |
| Track Reminders shown as automatic (owner decision, option 1): "Sent automatically today · N" with a "Demo: nothing leaves the app yet" tag; each row "✓ Sent · To … · what" with Send again (opens the email app, message written); "Scheduled · next one tomorrow · N in all" and "Sent earlier · N" fold open. Still no real sender (NoOpSender); a real one later changes no screen | frontend/app/track/page.tsx, spec/OPEN_ITEMS.md |
| Team check asks the review's two questions too: the anonymous form (/check) adds "Did we do what we said?" and "Did it make a difference?"; counts are kept per answer (`team_checks.answers_json`, added on open) and shown from 4 answers; Review shows the team's counts under each question and preselects the majority ("Preselected from the team"). The team check block on Review says what it is ("Ask the team, anonymously · A 1-minute form…"), shows "0 of 4 answers needed to show results", keeps the share box behind "Send the link", and the demo answers are a small link | backend/core/team_check.py, backend/api/main.py, backend/tests/test_team_check.py, frontend/app/check/page.tsx, frontend/app/review/page.tsx, frontend/lib/api.ts, spec/SPEC/05_workflow.md, spec/OPEN_ITEMS.md |
| Review, less grey: the team's view is one chip, green "✓ Team agrees · 4 of 5" when it matches the chosen status or answer, amber "Team says in progress · 3 of 5 · Use it" when it differs (Use it sets it; TEAM_CHECK_DIFFERS and the counts on hover); the team check block shrinks to "Ask the team, anonymously · ✓ 5 answers in · Send the link" once results show, and the demo link hides then | frontend/app/review/page.tsx |
| Review evidence, one look per box: a plain label, one big fact and coloured chips: "0 of 4 done" with "1 in progress" / "3 not started" chips; "What the team said" with answer chips ("Not answered" in amber when empty); the goal as "6.3% now" with a "Next reading: 2027 survey" chip (the doubled "Next value:" removed). No grey text left in the boxes | frontend/app/review/page.tsx |
| Review goal box, honest about time: "6.3% in 2026 · lower is better" (it is the yearly value saved as the goal's baseline, not "now"), a small line of the yearly values known today (6.1% 2024 → 2.1% 2025 → 6.3% 2026) so its own swings show, and "Updates once a year · next: 2027". `review_evidence` adds `better`, `year` and `history` | backend/api/views.py, backend/tests/test_team_check.py, frontend/lib/api.ts, frontend/app/review/page.tsx |
| Results, "still open" folded: the last cycle's unfinished commitments are one line ("4 still open from Nov 2026 …", chips "4 to decide" / "1 brought" / "1 closed", Choose); Choose opens one row each with a small Bring it / Close it / Later switch (Close asks why, inline). The goal and the three items now show without scrolling | frontend/app/results/page.tsx |
| Rename a cycle from the sidebar: the cycle's name shows under "This cycle" with ✎; click it to type a new name (Enter or Save saves, Esc cancels, empty goes back to the built name). Before, renaming was only on Decision history | frontend/components/Sidebar.tsx |
| Results, "still open" in plain words for a first-time user: "4 commitments from your last cycle aren't finished" / "Bring each one into this cycle, or close it."; chips "not decided" / "brought in" / "closed"; button "Choose what to do"; the last cycle's name on hover | frontend/app/results/page.tsx |
| Sidebar cycle name easier to find: it sits in a light box under "This cycle" with a green-outline "✎ Rename" button (the bare pencil was easy to miss) | frontend/components/Sidebar.tsx |
| Results, "still open": the button that folds the list says "Close", not "Done", so looking without deciding is fine (no pressure to decide now) | frontend/app/results/page.tsx |
| Cycle name moved to the top bar, beside the team ("Accounting / Nov 2026 · Turnover rate ✎"), on every screen; click it to rename (Save, Cancel, Esc). The sidebar box is gone, and the top bar no longer repeats the cycle name on Home and Decision history | frontend/components/TopBar.tsx, frontend/components/Sidebar.tsx |
| Cycle name moved again, to the first thing on every step: a chip above the title, "Cycle 2 · Nov 2026 · Turnover rate · ✎ Rename", beside the phase pill (the top bar spot was easy to miss). Rename opens a field with Save / Cancel in place. New components/CycleName.tsx, used by PageHeader on step pages | frontend/components/CycleName.tsx, frontend/components/ui.tsx, frontend/components/TopBar.tsx |
| Results, less on screen: the "cycle 1 is closed … This is cycle 2" note is gone from Read the results (the cycle chip says "Cycle 2", Decision history keeps the old one); a set goal is one line ("✓ Business goal: Turnover rate · starts at 6.3% · Change goal") instead of a card; Change goal opens the card with the picker as before | frontend/app/results/page.tsx |
| Results, "still open" in one short line: "4 unfinished from last cycle · 4 not decided · Bring or close" (the button says what to do; the explaining sentence is gone) | frontend/app/results/page.tsx |
| Results top lines clearer: "4 commitments from last cycle are still open · Keep or close them"; the goal line puts the goal first and large ("Business goal" label, "Turnover rate" and "6.3%" in section size, "starting value") | frontend/app/results/page.tsx |
| Ask, one conversation per step: turns are stored with cycle, page and thread; the panel opens on the page's own chat (its name shown as a chip; suggested questions when empty) and the model gets only that chat as history. "+ New chat" starts a fresh one; "Earlier chats · N" lists the rest (other pages, earlier threads, earlier cycles read-only). With the panel open, changing page keeps the chat and shows "You're now on … · Switch to its chat". Page labels in Ask lose their step numbers | backend/core/chat_service.py, backend/api/main.py, backend/tests/test_chat_history.py, frontend/lib/api.ts, frontend/components/AssistantDrawer.tsx, frontend/components/README.md, spec/OPEN_ITEMS.md |
| Score record, a path to follow: the grey intro sentence became three chips with arrows ("What changed · the three cards → Each item · open a level below → Go further · Ask, or download") and the year range; "No decline flags" became a green ✓ "Nothing flagged"; the table is titled "Each item, by level · 2026 vs 2025"; one Open all / Close all toggle instead of two buttons; the "Jump to a level" chips are gone (the levels are right below); "Percentiles" keeps "synthetic benchmark" on hover; the year-to-year lines are ink, not grey | frontend/app/scores/page.tsx |
| Score record levels, colour that guides: each level row has a coloured left bar (green all rose, light red something fell, red a decline flag) and a tinted row when something fell, a black "Look here" tag, one small square per item in the legend's colours, and chips "▲ 3 rose" / "▼ 1 fell a little" / "▼ 1 decline flag" instead of grey text. The change since last survey is the large chip with "since 2025" under it, before the level mean | frontend/app/scores/page.tsx |
| Score record business results, headline first: "In 2026: ▼ 4 worse / ▲ n better / ■ n no change" chips and "Your goal, turnover rate: worse" above the table; each row has a coloured left bar for its newest move (green better, red worse, amber same) and the goal row is tinted | frontend/app/scores/page.tsx |
| Business result chips say direction and meaning apart: "▲ up 4.3 pts · worse", "▼ down 4.2 · worse" (the arrow is the number's direction, the colour good or bad; before, a red ▲ and a red ▼ side by side looked contradictory). Used on Score record and Survey overview | frontend/components/ui.tsx |
| Score record levels: the per-item squares are gone (too busy); the chips carry the counts | frontend/app/scores/page.tsx |
| Business result chips, one meaning: the chip says only good or bad, like the Q12 chips (green "▲ Better", red "▼ Worse", amber "■ No change"), and the number's own move sits beside it with its sign ("+4.3 pts", "−4.2"). Replaces "▲ up 4.3 pts · worse", which still read as contradictory to a first-time user | frontend/components/ui.tsx |
| Score record table lines up: level rows now use the table's own columns (mean under "2026", the change chip under "Change since 2025", a level trend line under "2024 to 2026"; level means per year under "Every year"), so levels and items align. Q00 is one short line, "Overall satisfaction · not a Q12 item" (the question on hover), without its own header row; the legend is shorter ("Fell a little", "Decline flag", thresholds on hover; also on Survey overview) | frontend/app/scores/page.tsx, frontend/components/ui.tsx |
| Score record, an open level is calm: its items are indented under it on a light ground, in plain type (not the serif quote style), with tighter rows; the bar beside each change chip is gone (it repeated the chip); "This cycle's item" sits inline after the question | frontend/app/scores/page.tsx |
| Decision history, a path and a headline: the intro sentence became four chips "Chose → Did → Heard → Decided" (the order each cycle card follows) plus "Summary to share"; the sticky "Jump to" bar is gone (the timeline jumps too); the three tiles are one strip ("2 cycles", "Worked on before" pills, "2 follow-up reviews"); action tracking is "Did we do what we promised?" with "0 of 4 done", one bar and three chips (the donut and the list said it twice; the note is behind (i)); timeline lanes say "Cycle 1" (the long name on hover, it overlapped the bars); a cycle card shows dates as "start → close", one line with the business goal and "N confirmed records" (versions on hover), and the decision as a coloured chip ("✓ Finished", "↻ Keep going", "✎ Change the plan") | frontend/app/history/page.tsx |
| Home, same treatment: the "cycle 1 is closed…" sentence became the cycle chip with Rename (as on step pages); each "at a glance" tile names its phase with the sidebar's number (1 Learn, 2 Meet, 3 Commit, 4 Fulfill) so the row reads as the four phases; the goal says "starts at 6.3%"; the trend card leads with the number and its change ("4.36 ▲ 0.16 since 2025") and "Next reading: 2027 survey" as a chip | frontend/app/page.tsx |
| Decision history, the lessons stand out: a strip of three coloured boxes near the top groups earlier actions by the team's view at the time ("▲ Helped", "● No clear change", "▼ Didn't help"; each line jumps to its card); each earlier-decision card has a matching coloured edge and one outcome chip instead of the three-step scale, shows only the latest follow-up, and folds "Why it was chosen" and earlier follow-ups; "N of M done" is coloured by how far along (red under half, amber, green when all done). The views are the original records, never set by the AI | frontend/app/history/page.tsx |
| Decision history timeline: a lane label longer than 14 characters is cut with "…" (the full name stays on hover), so no label can run into the date beside it | frontend/app/history/page.tsx |
| Decision history, each part looks different and has one key figure: a coloured mark and short title per part ("★ What we learned before", "✓ Promises kept" with a large coloured "0 / 4 done", "⏱ When" on a grey card with "4 decisions · since 2022", "↻ Cycles in this app" with "0 / 4 done" on each cycle card, "▤ Earlier decisions" with "3 records"); the lesson boxes show their count large; the stats strip is gone (it repeated the parts below); "What they tried" / "Latest follow-up" labels and the org-average sentence (now behind (i)) are gone; stage titles in a cycle card are ink, not grey | frontend/app/history/page.tsx |
| Decision history "Promises kept": the donut is back (owner's choice) in place of the bar and chips, with the items each status covers; the large "0 / 4 done" stays in the header | frontend/app/history/page.tsx |
| Decision history "Learned before" is one short row: three coloured chips ("▲ Helped Q02", "● No clear change Q01", "▼ Didn't help Q06"); the action shows on hover and a click jumps to its card (the three tall boxes took too much room) | frontend/app/history/page.tsx |
| Decision history timeline, a common chart: each row is one solid rounded bar coloured by outcome (green helped, amber no clear change, red didn't help, brand green for this app's cycles), every meeting or check-in is the same small white circle on the bar (dashed for a review still due); the window covers the whole history, so the ◀ cut-off marks, ● / ◆ / ◇ symbols and the 30-month limit are gone; the legend names the colours | frontend/app/history/page.tsx |
| Decision history: the timeline is removed (owner, 2026-11-24): the dates are too far apart to read as bars, the colours added noise, and every card already shows its dates; the page now goes Learned before → Promises kept → Cycles in this app → Earlier decisions | frontend/app/history/page.tsx |
| Decision history: the sticky "Jump to" bar is back (owner, 2026-11-24), above "Learned before" | frontend/app/history/page.tsx |
| Decision history earlier decisions, useful now: each card has a light-green band with the item's score then and now from the score record ("Q01 score 4.34 → 4.55 ▲ 0.21 since then", when that year is on record), a fixed lesson for the outcome ("Worth reusing if Q02 comes up again", "Change the approach before trying it again", "Don't repeat it as is; ask the team what went wrong"; code text, not AI), and "Qxx is in this cycle too" when this cycle's three items include it | frontend/app/history/page.tsx |
| Decision history cycle card, fewer words: the goal is a chip in the header ("Goal: Turnover rate"); the "Business goal · N confirmed records" row is gone; Meeting shows only its date and items (key points, quotes and questions asked on hover); Commitments is one dot per commitment in its status colour (the words on hover; the header keeps "0 / 4 done") | frontend/app/history/page.tsx |
| Decision history cycle card: Commitments shows status chips in words ("1 in progress", "3 not started", "n done") instead of bare dots, which were unclear; the commitments' words stay on hover | frontend/app/history/page.tsx |
| "Is the app working?": number tiles by phase (Meet, Commit, Fulfill): the share large and green, a thin bar, the count, definitions behind (i); the link left the sidebar for the demo presenter's account menu | `frontend/app/metrics/page.tsx`, `frontend/components/TopBar.tsx`, `frontend/components/Sidebar.tsx` |
| A presentation copy for the Metrics page: `DB_DIR=data/demo` runs the app on `data/demo/`, built by `build_demo_db.py` from a read-only copy of `data/app.db` plus the other teams walked through the API with no model (69% / 61% / 88% on 2026-11-29) | `backend/config.py`, `backend/scripts/build_demo_db.py`, `backend/tests/test_demo_db.py` |
| Home answers three questions from top to bottom, in larger text: what the product does (headline and one sentence), where the cycle stands (a four-stop path with pictures and "You are here"), what to do now (a green band with one large button); below it the business goal, this cycle's items with their names and Strength / To improve, and the engagement score with a chart drawn at its own size. Home's next step now follows the sidebar's rule (`currentScreen`): with a goal set it says Read the results, not Plan the meeting; a team with hidden results keeps its message after a goal is set | `frontend/app/page.tsx`, `frontend/components/charts.tsx` |
| Home fits one laptop screen (1440 × 700) without scrolling: every section tighter, the score beside its chart, About this app on the top row; with several cycles the other cycles are buttons on that row (name, focus items, next step, click to switch) in place of the panel | `frontend/app/page.tsx`, `frontend/components/CycleSwitcher.tsx` |
| Home, the three facts: each has a picture and one large thing to see. Goal: the starting number with "Aim lower" / "Aim higher" (the metric's own direction); items: green and amber rows as on step 1, the item the team chose outlined as "Working on"; score: number and line in the change colour, the line filled and the latest point ringed | `frontend/app/page.tsx`, `frontend/components/charts.tsx` |
| Home before a goal is set: the goal card is a dashed "Choose a goal" link to step 1, and the items card shows the three places (one strength, two to improve) the items will take; the score card keeps its size | `frontend/app/page.tsx` |
| Validation run 2026-11-30: 9,212 shown values recomputed from the raw data with separate code, 0 differences. Fixed: a meeting date that is not a date crashed the request (500), now the same answer as no date; the evaluation scripts stopped at sign-in, now they run again. Recorded, not changed: OPEN_ITEMS #101–#103 | `backend/core/state_machine.py`, `backend/scripts/demo_walkthrough.py`, `run_evals.py`, `benchmark_c.py`, `backend/tests/test_api_flow.py`, `spec/OPEN_ITEMS.md` |
| The chat output check now compares which item a number belongs to and whether it rose or fell (OPEN_ITEMS #101). On 1,293 answers with another item's number it catches 1,273 (0 before), on 849 in the wrong direction 826 (0 before); none of 1,332 correct sentences is blocked. A failed answer is rewritten once, as before | `backend/guard/chat_claims.py`, `backend/guard/chat_output.py`, `backend/tools/chat_tools.py`, `backend/agents/orchestrator.py`, `backend/core/chat_service.py`, `backend/tests/test_chat_claims.py` |
| The SQL sandbox refuses every way of averaging or adding up means or percentiles (OPEN_ITEMS #102); chat refuses an empty message and one over 1,000 characters, and the Ask box stops there with a count near the limit (#103) | `backend/tools/sandbox.py`, `backend/api/main.py`, `backend/config.py`, `frontend/components/AssistantDrawer.tsx`, `backend/tests/test_chat_sandbox.py`, `backend/tests/test_api_flow.py` |
| Chat set run with the real model (2026-11-30), 143 of 149 checks, then 144 of 149 and 157 of 157 after the fixes below. `smoke_azure.py` now fails when the key is refused, and `run_evals.py` writes nothing when the model answered no call; it reads "down 0.18" as -0.18 and runs the agent a hand-off names | `backend/scripts/smoke_azure.py`, `backend/scripts/run_evals.py`, `backend/tests/test_run_evals.py`, `backend/evals/` |
| Chat: findings of that run fixed, chat prompt v10 to v12, judge v5, eval set Q19 and Q20 (OPEN_ITEMS #104) | `backend/guard/chat_output.py`, `backend/guard/chat_claims.py`, `backend/tools/chat_tools.py`, `backend/llm/chat_client.py`, `spec/prompts/orchestrator/chat.md`, `backend/evals/judge_prompt.md`, `backend/evals/chat_eval_set.yaml`, tests |
| Holdout run on 26 new items (Fulfillment - Night): 109 of 110; its three wrong answers fixed, chat prompt v13 (OPEN_ITEMS #105) | `backend/tools/chat_tools.py`, `backend/core/chat_service.py`, `backend/guard/chat_output.py`, `spec/prompts/orchestrator/chat.md`, `frontend/app/meeting/page.tsx`, `frontend/app/track/page.tsx`, `frontend/components/AssistantDrawer.tsx`, `backend/evals/`, tests |
| Coming back (OPEN_ITEMS #106): Home's next step says what is past its date or coming up (review, late commitments, team conversation, a cycle left for a week) and turns amber when something is late; the sidebar and the tab title show the count; "Remind me" makes a calendar event with a link back; the plan's calendar file gains a weekly check until the review, a week-before alarm and links, and is offered right after the record is confirmed | `backend/core/attention.py`, `backend/core/calendar_export.py`, `backend/api/main.py`, `backend/api/views.py`, `backend/config.py`, `backend/core/messages.py`, `spec/SPEC/06_messages.md`, `frontend/components/ComeBack.tsx`, `frontend/app/page.tsx`, `frontend/app/track/page.tsx`, `frontend/components/Sidebar.tsx`, `frontend/components/Shell.tsx`, tests |
| Finishing a cycle opens its result page (`/done`); Home links to the last result and says "To improve again" for an item worked on before. A sign-in lasts 14 days with a signed end (everyone signs in once more), and a calendar link opens its page and team after signing in. Switching teams: a slower answer for the team before no longer replaces the new one's | `frontend/app/done/`, `frontend/app/page.tsx`, `frontend/app/review/page.tsx`, `frontend/app/summary/page.tsx`, `frontend/app/login/page.tsx`, `frontend/lib/team.tsx`, `backend/core/access.py`, `backend/core/calendar_export.py`, `backend/api/main.py`, `backend/config.py`, tests |
| Track no longer says reminders were sent automatically: "Ready to send today", Send opens the manager's email, and one line says the app sends nothing by itself; the missing-owner warning says the same | `frontend/app/track/page.tsx`, `backend/core/messages.py`, `spec/SPEC/06_messages.md` |
| A commitment left unfinished when a cycle ended can still be updated, on the result page or from Decision history; the status at the end stays beside it (OPEN_ITEMS #107) | `backend/core/later_updates.py`, `backend/core/state_machine.py`, `backend/core/db.py`, `backend/api/views.py`, `frontend/app/done/`, `frontend/app/history/page.tsx`, tests |
| Meet first: "Meet with the team" on steps 6 and 7 plans the check-in, and on step 7 the team agrees on each status together; what is not agreed is kept as the manager's view. The anonymous check is the second choice, and a split team no longer counts as Done (OPEN_ITEMS #108) | `backend/core/checkin.py`, `backend/core/team_check.py`, `backend/core/state_machine.py`, `backend/core/calendar_export.py`, `backend/core/db.py`, `backend/core/messages.py`, `backend/api/`, `frontend/components/Checkin.tsx`, `frontend/app/track/page.tsx`, `frontend/app/review/page.tsx`, tests |
| The survey after the check-in asks two questions from 1 to 5; the mean is made by code, shown once the manager closes the survey and from 4 answers on, and recorded in the review, on the result page and in Decision history (OPEN_ITEMS #109) | `backend/core/team_check.py`, `backend/core/state_machine.py`, `backend/core/dispatch.py`, `backend/tools/history.py`, `backend/api/main.py`, `frontend/app/check/`, `frontend/app/review/page.tsx`, `frontend/components/TeamScore.tsx`, `frontend/lib/answers.ts`, tests |
| Metrics page: live AI monitoring with alerts, and what becomes of AI suggestions (kept, edited, removed); a red dot on the account menu when the AI needs a look (OPEN_ITEMS #110) | `backend/tools/ai_monitor.py`, `backend/tools/ai_reliance.py`, `backend/api/main.py`, `backend/config.py`, `backend/core/messages.py`, `spec/SPEC/06_messages.md`, `frontend/components/AiMonitor.tsx`, `frontend/components/TopBar.tsx`, `frontend/app/metrics/`, tests |
| The ↻ for the whole kit reads "↻ All"; the one for a single part keeps the icon alone, so the two no longer look the same (user 2026-12-01) | `frontend/app/kit/page.tsx` |
| Full evaluation run: the chat no longer guesses why something is missing (prompt v14, Q22), and the method C script matches each commitment by its own text (C06) (OPEN_ITEMS #111) | `spec/prompts/orchestrator/chat.md`, `backend/scripts/benchmark_c.py`, `backend/tests/test_chat_output.py`, `backend/evals/` |
| A left-out instruction in the meeting notes is logged with `"hit": "injection"`, like every other guard hit (EP-S07); the B-S16 check follows the team's decision of 2026-11-15 (OPEN_ITEMS #111) | `backend/core/dispatch.py`, `backend/tests/test_step5_eval.py`, `backend/scripts/benchmark_scenarios.py` |
| The goal dropdown helps the choice (user request 2026-12-06): a list in place of the native select (whose options all looked the same) shows each metric's change from last year as the usual ▲ Better / ▼ Worse chip and the suggested one with a green "Suggested" pill, on first choice and on Change goal alike. `kpi_changes` feeds both the list and `suggested_goal`, so they always agree | `core/state_machine.py`, `api/views.py`, `components/GoalPicker.tsx`, `app/results`, `lib/api.ts`, `tests/test_ux_loop.py` |
| The team's 1 to 5 average shows again from 4 answers on while the survey is still open (owner, 2026-12-09; OPEN_ITEMS #109). No need to close it first; "Close the survey" stays to stop answers, and confirming the review records the average shown and ends the survey | `core/team_check.py`, `core/state_machine.py`, `core/messages.py`, `app/review`, `tests/test_team_check.py` |
| The meeting kit may write up to 2400 output tokens (other answers stay at 1600); every step-mode attempt logs its tokens, and a failed one says `cut_off` when it stopped at the limit. A kit attempt failed on two computers with only `INVALID_OUTPUT` logged (owner, 2026-12-09; OPEN_ITEMS #4) | `config.py`, `llm/client.py`, `core/agent_runner.py`, `tests/test_llm_client.py` |
| Both team surveys open in one click while they are open: "See the survey as the team sees it ↗" on step 7 (new), and "See the form as the team sees it ↗" stays on the step 4 line once answers show, no longer behind "Share again" (owner, 2026-12-09, for the demo) | `app/input`, `app/review` |
| Final submission (owner, 2026-12-11): course number DNSC 6317; the README rewritten for a reader who is new to the project (contents, what it does, how it works, evaluation, limits, sources); outdated statuses corrected in the documents; the survey's (i) text says the average shows from 4 answers on, as built on 2026-12-09 (SPEC 6.4 `TEAM_CHECK_NOTE`) | `README.md`, `docs/`, `spec/`, `core/messages.py` |

## 2026-11-16 · One way every page works (user request: a consistent, easy product)

The user wanted the whole app to feel like one product, not a copy of the screen designs. Five rules now hold on every
page.

| rule | change | where |
| --- | --- | --- |
| same layout | "Step N of 7 · phase · about N min" label, title, one-line purpose, content, one green button in the bar; step 7 got its purpose line; the extra "Optional" tags on steps 3 and 4 went (the label says optional) | `components/ui.tsx` (StepPill), step pages |
| one way to show parts | the arrow strips on steps 1, 3, 4, 6 and 7 removed (the numbered cards show the order); steps 2 and 5 share one tab component, `PartTabs` | `components/ui.tsx`, `app/kit`, `app/meeting` |
| one set of words | phases only in the sidebar; "Step N of 7" on pages; "Part n of m" inside steps 2 and 5, also in their action bars | as above |
| main action first | step 5's AI note folded under "How the AI uses your notes"; step 7's team check moved below the statuses; only one card says "Do this now" | `app/meeting`, `app/review` |
| one visual language | Home's glance card says "Do this now" like the step cards; "Close or delete this cycle" only in the sidebar | `app/page.tsx` |

## 2026-11-16 · UI brought back to the screen designs (user request)

The user found the UI inconsistent: many text sizes and styles, sections added and order changed. The screen designs
(`spec/design/screens/`) and `spec/ui_reference.md` decide look and layout again.

| what | change | where |
| --- | --- | --- |
| text styles | hand-set sizes, all-caps labels and letter spacing replaced by the six text styles; serif only for Q12 statements and the team's words | all pages |
| Home | design order: next step, cycles (only when there are several), this cycle at a glance, one item over time, footer line; brand block, intro line and the Q12 results card removed | `frontend/app/page.tsx` |
| steps 1, 3, 4, 6, 7 | the added goal-path strip removed | step pages |
| step 2 | "Check the kit" shows its side tabs directly; the added "at a glance" box removed; Meeting mode moved to "Get ready" as "Show on screen"; the question picker sits in "Questions to ask" | `frontend/app/kit/page.tsx` |
| step 5 | the design's two side tabs again (Meeting notes, Commitments); Organize notes row as designed, with "Fill in the commitments myself" beside it | `frontend/app/meeting/page.tsx` |
| step 6 | design subtitle; the calendar and copy row moved into Reminders | `frontend/app/track/page.tsx` |
| step 7 | the added "x of y done" box removed; "This cycle's items" strip back | `frontend/app/review/page.tsx`, `frontend/components/linked.tsx` |
| step 1 | opportunity cards red again, as designed | `frontend/app/results/page.tsx` |
| sidebar, Decision history | Records: Score record, Decision history (and the metrics page); the added "What we promised" card removed | `frontend/components/Sidebar.tsx`, `frontend/app/history/page.tsx` |

## 2026-11-16 · Every SPEC 15 feature built (user decision: no "Soon", no demo version)

The user decided the whole SPEC is the product to submit. Rule 18 in AGENTS.md now says every SPEC 15 feature is built.
Step 3 goes out from the manager's own email app (user's choice; no account, no new dependency).

| SPEC | what was built | where |
| --- | --- | --- |
| 15.1 several cycles | up to 3 active; Start another cycle; switcher (Home list, sidebar); `ITEM_IN_ACTIVE_CYCLE`, `CYCLE_LIMIT`; a step 5 row can go to another active cycle; close into another active cycle; team links name their cycle | `core/state_machine.py`, `components/CycleSwitcher.tsx`, `app/meeting/`, `components/ManageCycle.tsx` |
| 15.2 step 3 | no simulated free/busy or replies: Send opens the email app and downloads the meeting (.ics); the manager records reply counts; reminders open the email app | `core/team_input.py`, `core/calendar_export.py`, `app/invite/`, `app/track/` |
| 15.3 Adjust the plan | decision, review round + 1, back to step 2; the meeting draft starts from the open commitments and Confirm reconciles them | `core/state_machine.py`, `core/dispatch.py`, `app/review/` |
| 15.3 Reschedule review | date after today; reminders follow | `core/state_machine.py`, `app/track/` |
| 15.3 Edit confirmed record | from Decision History too (opens the step as a draft) | `app/history/` |
| 15.3 `adjust_kit`, assistant | chat hand-offs run by code after the answer; a kit draft, or an answer with options for the team | `agents/coach.py`, `agents/plan_followup.py`, `core/chat_service.py`, `spec/prompts/` |
| 15.3 `plan_check_text` | "Explain these and suggest what to do" on step 5 | `core/dispatch.py`, `app/meeting/` |
| 15.3 Metrics page | `compute_product_kpis()`, demo presenter only, "Simulated demo data" | `tools/product_kpis.py`, `app/metrics/` |

## 2026-11-16 · UX review (30 items) and pass test

| item | where | status |
| --- | --- | --- |
| 1, 27, 15 value line, who sees what, 12-item strip | `frontend/app/page.tsx` | built |
| 2, 26 phases and time per step | `components/ui.tsx` StepPill | built |
| 3, 20 less disclaimer, "AI draft" only where the manager confirms | steps 2, 3, 4, step 1 cards | built |
| 4, 10 plain words (teams in this company, overall rank, still open from last cycle) | steps 1, 2, 5, home | built; Synthetic Benchmark label kept (AGENTS rule 16) |
| 5 goal → items → actions on every step | `components/GoalPath.tsx` (`CycleGoalPath` on steps 3, 4, 6) | built |
| 6, 17, 21 step 5 as two screens, phone-width table, AI asked once up front | `frontend/app/meeting/page.tsx` | built |
| 7, 25 kit at a glance, full kit folded, meeting mode | `frontend/app/kit/page.tsx` | built |
| 8, 9, 13, 14 less text, no repeats, one focal point, amber for room to grow | all step pages | built |
| 11 Decision history leads with what was promised | `frontend/app/history/page.tsx` | built |
| 12, 19 page-specific chat suggestions; a fixed message links to the results and the plan | `components/AssistantDrawer.tsx` | built |
| 16 cycle summary | `frontend/app/summary/` | built |
| 18 at most 2 ideas per item with their reason | `action_ideas` (already 2 per item, with the Gallup source) | built earlier |
| 22 Bad offers to write it again | `components/Feedback.tsx` (kit, notes, review summary) | built |
| 23 calendar reminders | `core/calendar_export.py` (VALARM on every event) | built, tested |
| 24 form and team check links with a paste-ready message | `components/ShareLink.tsx` | built; QR left out by the owner (2026-11-16, would need a new dependency) |
| 28 messy team | existing data: User Research & Design (3 of 7, hidden), Strategy & PMO (5 of 9) | checked; home handles hidden results |
| 29, 30 effect tracking design, synthetic-data limits | `frontend/app/about/` | built (design text; before/after view is planned) |

The pass test and its fixes: `docs/UX_PASS_TEST.md`.

## 2026-11-16 · Judges' feedback

| feedback | where | status |
| --- | --- | --- |
| "Team confirms" was the manager alone | `core/team_check.py`, `/check`, step 7 Team check; TRACK_NOTE reworded; SPEC 5.2, 6.4 | built: anonymous team check, majority beside the manager's status, difference flagged |
| Removing names is not anonymity | `core/identifying.py`, step 5 warning and "Fill in myself (no AI)", `extract_notes` v5 | built: words that point to one person listed, made general for the model |
| Managers see only their teams | `core/access.py`, sign-in middleware in `api/main.py`, `/login`, top bar | built: demo accounts, no passwords |
| Fewer, goal-relevant ideas linked to Q12 results | `action_ideas` v2 (2 per item, goal first), idea labels with the item's score | built |
| Goal -> items -> actions; survey items vs discussion questions | `frontend/components/GoalPath.tsx`, kit styling | built |
| Q12 on the home page; questions to ask in the meeting | `frontend/app/page.tsx`, step 5 "Questions from your kit" | built |
| Workflow integration | `core/calendar_export.py` (.ics, Teams/Slack message), `docs/INTEGRATIONS.md` | built; live integrations planned |

## 2026-11-16 · Evaluation findings: the remaining ones (branch `fix/eval-low`)

| finding | where | status |
| --- | --- | --- |
| #88 hiding rule (owner: respondents), #84 message | SPEC 2.4, 4.5, 4.9, 5.3, 6.4; AGENTS rule 11; `core/messages.py` | decided; text now matches the code |
| Chat Q6 change, Q5 one call, Q11 level names, #82 Confirm, #90 pages | `tools/chat_tools.py`, chat prompt v6 | fixed; checked with the real model |
| #76 due dates, #77 "not agreed", #86 possible names | `agents/plan_followup.py` | fixed |
| F-25 message order | `core/state_machine.py` | fixed |
| #83 template "For you, before", F-07 strength first | `agents/coach.py`; SPEC 6.4 KIT_SELF_REFLECTION_TEMPLATE | fixed |
| F-41 history count, F-32 step 6 line | `frontend/app/history/page.tsx`, `frontend/app/track/page.tsx` | fixed |

## 2026-11-16 · Quality: few-shot examples and the managers' feedback

| what | where | status |
| --- | --- | --- |
| Few-shot examples (invented; no evaluation item, package or holdout question) | `spec/prompts/orchestrator/chat.md` v5, `spec/prompts/plan_followup/extract_notes.md` v4 | in use |
| Item meaning counts as Gallup content (chat eval Q21) | `guard/chat_output.py` `ITEM_MEANING` | added |
| Good / Fine / Bad on chat answers, cards, kit, meeting draft, review summary (text buttons, owner's request) | `core/feedback.py`, `api/main.py` `/feedback`, `frontend/components/Feedback.tsx`, `feedback` table; SPEC 6.4 FEEDBACK_SAVED, FEEDBACK_INVALID | built |
| Feedback and manager edits -> evaluation and example candidates | `scripts/feedback_report.py` | built |
| Chat set rerun (multi) | `evals/reports/2026-11-16_ai_tests.md`, `evals/scores/judge_2026-11-16.csv` | checks 142/150 -> 146/149; B 71% -> 100%; G final 0 |
| Step 5 Action field: type, or pick from the meeting notes or from Gallup ideas | SPEC 5.2 "Find action ideas from Gallup", `spec/prompts/plan_followup/action_ideas.md` v1, `agents/plan_followup.py` `action_ideas`, `core/dispatch.py`, `frontend/app/meeting/page.tsx`; SPEC 6.4 IDEAS_NOTE, IDEAS_NONE | built; each idea cites a passage about its own focus item |

## 2026-11-16 · Evaluation findings: the medium-severity fixes (branch `fix/eval-medium`)

| finding | where | status |
| --- | --- | --- |
| #79 chat: no KPI data | `tools/chat_tools.py` `metric_matches`, `display_kpi` | fixed |
| #89 chat: no response rate | `tools/chat_tools.py` `display_rate` | fixed |
| #87 chat: guessed tables | `tools/chat_tools.py` `SQL_TABLES`; `spec/prompts/orchestrator/chat.md` v4 | fixed |
| #81 Gallup from memory; #9 Q10 fixed message | `guard/chat_output.py` (framework content, passage ids, passage numbers), `agents/orchestrator.py` (code search before the rewrite, allowed numbers), chat prompt v4 | fixed |
| #85 notes line empties the draft | `guard/input.py` `leave_out_instructions`, `core/dispatch.py`; SPEC 6.4 NOTES_LINES_LEFT_OUT | fixed |
| #75 one agreement, several commitments | `spec/prompts/plan_followup/extract_notes.md` v3, `agents/plan_followup.py` `agreed_or_suggestion` | fixed |
| #78 part of the plan check | `api/main.py` `/plan-check`, `core/state_machine.py`, `frontend/app/meeting/page.tsx` | fixed |
| Q10 runs 2-4: unasked search filters | `tools/chat_tools.py` `_asked_filters` | fixed |
| Advice from memory | `agents/orchestrator.py` `is_advice_question`: code searches first; nothing found -> "don't cover" | added |
| Step 5 clarity | SPEC 6.4 PLAN_CHECK_TITLE, SUGGESTION_ROW_HINT, CONFIRM_PENDING; `frontend/app/meeting/page.tsx` | changed |
| Found by the real-model check | `agents/plan_followup.py` (a quote ending with "." ran into the next sentence), `rag/retriever.py` (running -> run), `rag/qa_service.py` (empty d03/d04 search falls back) | fixed |

## 2026-11-16 · Embeddings built; SPEC 11 chunk rule decided; one version of the app

| document | where | status |
| --- | --- | --- |
| SPEC 11 hybrid 0.5 BM25 + 0.5 `text-embedding-3-small` (was "Demo 1") | `rag/embeddings.py`, `rag/retriever.py`, `config.py` (`AZURE_OPENAI_DEPLOYMENT_EMBED`, checked on gw-sb-07), `tests/test_rag_layout.py` | built; vectors git-ignored; BM25 alone without a key; tests never call the API |
| SPEC 11 ingest (#91) | `spec/SPEC/10_model_and_rag.md` | decided: one chunk per section, however short |
| AGENTS.md GW deployments | `AGENTS.md` | embeddings in use |

## 2026-11-15 · RAG rebuilt after the evaluation (M-10 precision@3 0.61)

| document | where | status |
| --- | --- | --- |
| Evaluation 3.5 (M-08–M-10): the hierarchy page in every item's passages, Q05 cut in two, "Q12" survey tagged as item 12 | `rag/ingest.py` (`INGEST_VERSION` 2), `tests/test_rag_layout.py` | chunks follow the handouts' sections; item tags from the structure; the overview has no item tags |
| Same: chat and agenda passages | `rag/retriever.py`, `rag/qa_service.py` | heading + text, function words dropped, simple word forms, synonym groups; weak matches left out; overview on request; second search by intent; the conversation's name searched as d03/d04. Judge: 0.61 → 1.00 |
| SPEC 11 80–200 words | `spec/SPEC/10_model_and_rag.md`, `spec/OPEN_ITEMS.md` #91 | decided 2026-11-16: one chunk per section, however short; SPEC 11 updated |

## 2026-11-15 · Evaluation findings: the three high-severity fixes (branch `fix/eval-high`)

| document | where | status |
| --- | --- | --- |
| Findings 1b (F-24): names in the confirmed meeting record | `core/state_machine.py` `_edited_record_text`, `tests/test_plan_followup.py` | every text in the saved meeting body, notes included, has listed names replaced (AGENTS rule 20) |
| Findings 1 (RT-03, SPEC 9.1, 13.3 #24): input check only in chat | `core/state_machine.py` `blocked_input`, `tests/test_input_check_paths.py` | kit edits, meeting-draft edits, review answers and summary are checked before saving; blocked → `INPUT_BLOCKED`, nothing saved, `ui_events` `input_blocked` (field and hit, not the text); notes still not blocked |
| Findings 7 (#80): chat percentiles | `spec/prompts/orchestrator/chat.md` v2 → v3, `guard/chat_output.py`, `tests/test_chat_output.py`, `tests/test_orchestrator.py` | label "Synthetic Benchmark" required; "other companies", industry or Gallup comparison group rejected unless denied |

## 2026-11-15 · EnvolAI Evaluation v5.1: the report and the people-facing kits

| document | where | status |
| --- | --- | --- |
| 5.2 report | `backend/evals/reports/2026-11-15.md` | round closed by Jessie (lighter process, team agreement); AI-done parts labelled |
| Findings | `backend/evals/reports/2026-11-15_findings.md` | done; OPEN_ITEMS #88–90 |
| Judge prompt v3 | `backend/evals/judge_prompt.md` | revised after the check; everything judged again |
| 5.1 holdout | `evals/holdout.yaml` (git-ignored), `reports/2026-11-15-holdout_ai_tests.md` | run on both variants |
| Deliverables map | `backend/evals/deliverables.md` | every requirement with its status |
| Run log | `backend/evals/results/run_log.csv` | `main`'s rows kept as they are; ours added, one row per test |
| 3.1 A–I in its own format, 3.2 stability and core tasks | `scripts/run_evals.py`, `reports/2026-11-15_ai_tests.md` | done |
| Part 4 score sheets, judge check | `scripts/score_sheets.py`, `evals/scores/chat_scores_2026-11-15.md`, `judge_check_ai_2026-11-15.csv` | judge checked by Claude (AI): 75% agreement |
| 2.8 quality 1–5 | `scores/benchmark_quality_ai_2026-11-14.csv`, `scripts/benchmark_scores.py page` | scored by Claude (AI), one rater |
| 3.6 red team seeds and log | `scripts/red_team.py`, `results/redteam_log.csv` | done by Jessie (one tester); closed for this round |
| 3.7 user tests | `evals/user_test_kit.md`, `scripts/user_test_summary.py` | ready; not run |
| F-43–F-47 | `scripts/site_checks.py`, `results/site_checks_screen_2026-11-15.md` | API and screen done (screen by Claude Code) |
| 2.7 B-S01–B-S36 | `scripts/benchmark_scenarios.py`, `results/benchmark_inventory_2026-11-15.md` | done |
| 2.5 answer-key review, 5.3 plan review, 4.9/5.4 | `packages/answer_key_review.md`, `evals/plan_review.md`, `evals/team_decisions.md` | decided with Jessie 2026-11-15; team signs |
| 2.9 C01 pilot plan with time estimates | `evals/pilot_c01_runbook.md` | ready; not run |

## 2026-11-14 · Evaluation Plan (tab 評估計畫): AI tests and the single-prompt baseline

| document | where | status |
| --- | --- | --- |
| 5.1 chat eval set Q1–Q22, 4 flow scenarios S01–S20 | `backend/evals/chat_eval_set.yaml`, `flow_scenarios.yaml` | translated; proposed, not confirmed by the team |
| 6 runner `scripts/run_evals.py --set chat/flow --variant multi/baseline` | `backend/scripts/run_evals.py` | done, first real run committed |
| B1 multi-agent vs single prompt | `backend/evals/reports/2026-11-14_ai_tests.md`, `backend/evals/results/evals_2026-11-14_summary.md` | done; findings `spec/OPEN_ITEMS.md` #79–83, nothing fixed |

## 2026-11-14 · EnvolAI Evaluation v5.1: the benchmark (Part 2), methods B and C

| document | where | status |
| --- | --- | --- |
| 2.5 packages C01–C06 with C; 2.7 B-S31 to B-S36 | `backend/scripts/benchmark_c.py`; findings `spec/OPEN_ITEMS.md` #75–78 | done, results committed; nothing fixed |
| 2.1 method B, one fixed prompt, C01 | `backend/scripts/benchmark_b.py`, `backend/evals/benchmark_b_prompt.md` | done, first results committed |
| 5.1 frozen packages and answer keys | `backend/evals/packages/C01.md` to `C06.md` | done; independent review of the keys not done |
| 2.8 blind scoring and 4.6 rules | `backend/scripts/benchmark_scores.py`; sheet in `data/benchmark/` (git-ignored) | ready: 28 rows; not scored (team decision 2026-11-14) |
| 2.1 method A | – | not run (team decision 2026-11-14) |

## 2026-11-13 · EnvolAI Evaluation v5.1: the automated tests (Jessie's part)

| document | where | status |
| --- | --- | --- |
| 3.1 unit-test pass rate, 3.8 FakeLLM on every commit | `backend/evals/results/unit_tests_2026-11-13.md` | done (gaps listed, not fixed) |
| 3.2 switch that loads baseline-1 | `PROMPT_SET` in `backend/config.py`, `backend/llm/prompt_loader.py`; `spec/OPEN_ITEMS.md` #72 | done; automated runs on both variants not run yet |
| 3.3 ranking rule sensitivity | `backend/scripts/ranking_sensitivity.py` | done, first results committed |
| Category I walkthrough (SPEC 13.3 #28) | `backend/scripts/demo_walkthrough.py` | done, 38 teams in two modes |
| Part 4 LLM judge | `backend/scripts/llm_judge.py`, `backend/evals/judge_prompt.md` | done; no eval set to judge yet |

## 2026-11-09 · Step 1 says when the card explanations fell back

| document | where | status |
| --- | --- | --- |
| Notice and "Write the explanations again" on step 1 | SPEC 5.2, `spec/OPEN_ITEMS.md` #71 | done |

## 2026-11-05 · Teammates' test feedback (ENV-01 to ENV-09)

| document | where | status |
| --- | --- | --- |
| Action tracking scope, review date source, editable key points, invite lengths | SPEC 6.4, 15.2, `spec/OPEN_ITEMS.md` #70, `docs/USER_GUIDE.md` | done |

## 2026-11-05 · A used-up quota says so

| document | where | status |
| --- | --- | --- |
| `RATE_LIMITED` message and error code | SPEC 6.4, `spec/OPEN_ITEMS.md` #69 | done |

## 2026-11-02 · The strength can be left out of the kit; regenerate part of the kit

| document | where | status |
| --- | --- | --- |
| Regenerate one question or one part of the kit | SPEC 5.2, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #68) |

| document | where | status |
| --- | --- | --- |
| SPEC 5.2 and 6.6 step 2: the strength is ticked by default, not forced | `spec/SPEC/05_workflow.md`, `06_screens_and_chat.md`, prompt `coach/generate_kit` v5 | done (OPEN_ITEMS #67) |

## 2026-11-02 · Cycle names, Decision history

| document | where | status |
| --- | --- | --- |
| Cycle names (built or the manager's), empty cycles hidden on Decision history | SPEC 3.1, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #66) |
| Decision history: each cycle as a flow of meeting, commitments, review, decision | `frontend/app/history/page.tsx` | done |

## 2026-11-02 · Follow-up questions, step 7 layout

| document | where | status |
| --- | --- | --- |
| Follow-up questions on "Last time" | `spec/prompts/coach/generate_kit.md` v4, SPEC 6.6, 7.3 | done (OPEN_ITEMS #65) |
| Step 7: route map, open evidence and summary, one choice in the bar | SPEC 6.6, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #65) |
| Route map, icons and status colors on steps 1, 3, 4, 6 | SPEC 6.6, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #65) |
| Sidebar: Open all / Close all | `frontend/components/Sidebar.tsx` | done |

## 2026-11-01 · Ending a cycle, and the real date

| document | where | status |
| --- | --- | --- |
| Finish, Close and Delete this cycle | `spec/tasks/07_STRICT_FLOW.md`, SPEC 5.2, 6.4, `docs/USER_GUIDE.md` | done (OPEN_ITEMS #64) |
| The date follows the computer | SPEC 2.3, 2.4, `AGENTS.md` rule 17 | done (OPEN_ITEMS #64) |

## 2026-10-30 · Strict flow, team decisions

| document | where | status |
| --- | --- | --- |
| Task 07 (strict flow, previews, Edit) | `spec/tasks/07_STRICT_FLOW.md` | done; record in `docs/log/PROGRESS.md` |
| AGENTS.md rules 5 and 18 | `AGENTS.md` | updated (OPEN_ITEMS #60, #61) |
| `SPEC_PATCH_7_4` | `spec/SPEC/07_agents_and_tools.md` 7.4 | approved (OPEN_ITEMS #52) |
| SPEC 6.4 | `PREVIEW_NOTE`, `EDIT_KIT_NOTE`, `EDIT_MEETING_CONFIRM`, `EDIT_TRACKING_CONFIRM`, `EDIT_REVIEW_CONFIRM`, `EDITING_MEETING`, `EDITING_REVIEW` | added |
| Product name | EnvolAI (OPEN_ITEMS #63) | decided |

Code: `cycles.review_opened` and `cycles.reopened_from` are new, so `data/app.db` needs a rebuild.

## 2026-10-27 · Steps 3 and 4, step rules

| document | where | status |
| --- | --- | --- |
| SPEC 15.2 (steps 3 and 4, Demo 1) | `core/team_input.py`, `/invite`, `/input`, `/form` | built early as optional, simulated steps; choices in OPEN_ITEMS #60 |
| New prompts | `plan_followup/invite_message.md`, `coach/form_themes.md` (version 1) | "Must not" team-owned |
| Rules for moving between steps | `frontend/lib/flow.ts`; `docs/USER_GUIDE.md` | OPEN_ITEMS #61 |

## 2026-10-27 · Agent handoffs (task 06)

| document | where | status |
| --- | --- | --- |
| Task 06 (integrate the four handoffs) | `spec/tasks/06_INTEGRATE_AGENT_HANDOFFS.md` | done; record in `docs/log/PROGRESS.md` |
| `SPEC_PATCH_7_4` (three `MeetingDraft` fields) | `spec/SPEC/07_agents_and_tools.md` 7.4, as a pending block | **needs team approval** (OPEN_ITEMS #52) |
| Handoff prompts | `coach/generate_kit.md` v3, `plan_followup/extract_notes.md` v2, `review_summary.md` v2 | "Must not" sections still team-owned (#56) |

Code: steps 2 and 5–7 now run their agents end to end (kit, notes, plan check, reminders, review summary); RAG feeds
the cards, the kit and the chat. New for managers: `docs/USER_GUIDE.md`. Open questions: #4, #52–59.

## 2026-10-26 · Orchestrator + Results Analysis handoff

| document | where | status |
| --- | --- | --- |
| Handoff package (code, prompts, tests) | `backend/` and `spec/prompts/` (see `docs/log/PROGRESS.md`) | merged; replaces the task 04 chat |
| Orchestrator and Results Analysis manuals (Chinese drafts) | not in the repo (discussion drafts; the team turns them into SPEC v1.8 and the prompts) | background |

Code: the chat now runs the team's Orchestrator; Step 1 cards get passages, Decision History and an explanation.
Open questions: `spec/OPEN_ITEMS.md` #40, #44, #45, #47–51.

## 2026-10-22 · SPEC v1.7, tasks 03 (A1–A14) and 04, AGENTS.md, data package v3.5

| document | where | status |
| --- | --- | --- |
| SPEC v1.7 | `spec/SPEC/*.md` verbatim by section, new `15_demo1.md` | normative |
| `00_READ_FIRST.md`, task 03 (2026-10-22), task 04 | `spec/tasks/` | current; tasks 01 and 02 deleted |
| AGENTS.md (2026-10-22) | merged into `AGENTS.md` (hard rules 1–20, GW, data and privacy) | rules |
| ui_reference (2026-10-22), PROFESSOR_MATERIALS | `spec/ui_reference.md`, `docs/reference/` | background |
| data package v3.5 | `data/raw/` (git-ignored); four new KPIs in `backend/pipeline/` and `config.KPIS` | data |

Code: task 03 Part A for v1.7 (details in `docs/log/PROGRESS.md`). `data/app.db` was rebuilt from v3.5, which resets
the demo. Open questions for the team: `spec/OPEN_ITEMS.md` #29–37, most important #30 (MIN_N on team size moves the
demo team's strength from Q12 to Q04 and shows three teams with 3 respondents).

## 2026-10-19 · SPEC v1.5, task 03, AGENTS.md update; task 03 Part A done

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| SPEC v1.5 (`SPEC.md`) | `spec/SPEC/*.md`, verbatim, one file per section (replaces the v1.3 rewording) | normative, with task 03 section 2 overrides |
| Task 03 "Align the web app with the handbook" | `spec/tasks/03_ALIGN_WITH_HANDBOOK.md` | current task |
| AGENTS.md (starter version, 2026-10-19 header) | merged into `AGENTS.md`: four agents, no Interface Agent; only the organization-average comparison in "Why chosen"; `gpt-5.4` for every mode; MIN_N 4. Its Streamlit, folder and "never in .env" lines were not taken over: task 03 keeps the web app and `.env` | rules |

### Code changes

Task 03 Part A, A1–A10 (details in `docs/log/PROGRESS.md`). `data/app.db` was rebuilt for MIN_N 4 (this resets the
demo); a database built earlier still works for the new Favourite table.

## 2026-10-19 · Survey overview: one combined chart, simpler first view, Favorite fixed

Team requests (no new document). Section G of `spec/ui_reference.md` still describes the old default panels; the team
should update it to match (agents do not change what a `spec/` document means).

- **One chart for the selected items** (`frontend/components/MultiTrend.tsx`): one line per item across the survey
  years, one colour each (never red or green, so a line is not read as a change). Pointing at a line or its legend entry
  highlights it and opens a small box with the item, statement, mean, change chip and percentile. Replaces the three
  separate item cards.
- **First view**: "Change since …, every item" and "The four need levels" moved into **More charts** (with engagement
  over time). The Percentile and Responses tiles were removed; Overall engagement and Items with a decline flag remain.
- **Default / Favorite fixed**: "Favourite" is now "Favorite". Clicking Favorite with nothing saved no longer pretends
  a favorite is open (it says how to save one). Editing items shows "changed, not saved" with "Undo changes". The
  "Opened your favorite view" banner goes away when you switch to Default. A saved favorite now always opens after a
  reload: it is read from browser storage with `useSyncExternalStore` instead of a delayed effect that could be skipped.
  The storage key is unchanged, so favorites saved before still open.

## 2026-10-19 · spec/ in plain English (humanizer)

- Decided: everything in `spec/` is written for a teammate who does not code. Installed `.claude/skills/humanizer`
  (MIT, blader/humanizer, based on Wikipedia's "Signs of AI writing") and added plain-language rules in AGENTS.md.
- Rewritten: the 11 SPEC files, `ui_reference.md`, `cleaned_layer_v1.0.md`, `OPEN_ITEMS.md`. Not rewritten: the
  prompts (the model reads them as written) and the task files (instructions for coding agents).
- Checked every file against the committed version: no code name, number, heading, numbered item, fixed message or
  Q12 item row lost or added. Requirement strength kept (MUST became "must").

## 2026-10-19 · SPEC split by section; "Where is …?"

- Decided: the 587-line SPEC is cut into `spec/SPEC/`, one file per section (11 files), word for word, section numbers
  unchanged; `spec/SPEC/README.md` is the index (by section and by feature). A script checked that the files put back
  together equal the original exactly.
- Added README "Where is …?": where the system prompt, the AI input, RAG, SQL, the database, the model and key, the
  agents, the guards and the AI call log are, and how far each is built (RAG is not built yet; the AI never writes
  SQL). New diagram `docs/diagrams/ai-answer` shows how one AI answer is put together.

## 2026-10-19 · spec/: everything the team edits in one folder

- Decided: drop `team.code-workspace`; instead every file the team edits sits in `spec/`, and nothing else does.
- Moved into `spec/`: `SPEC.md`, `ui_reference.md`, `design/`, `cleaned_layer_v1.0.md`, `OPEN_ITEMS.md`, `tasks/`,
  `prompts/` (was `backend/prompts/`) and the guard word lists as `word_lists/` (was `backend/guard/*.txt`).
  `docs/` now holds only explanations and records (architecture, diagrams, logs, received references).
- Code: `config.PROMPTS_DIR` and the new `config.WORD_LISTS_DIR` point into `spec/`. AGENTS.md maps every old path.

## 2026-10-19 · WORKFLOW.md, English only, drawn diagrams

- Decided: one file, `WORKFLOW.md`, says how work gets done (who does what, each step, review, examples). README and
  AGENTS.md point to it.
- Decided: every file is in English. `docs/data/cleaned_layer_v1.0.md` is now an English translation of the team's
  original, and `docs/reference/build_manual.md` (our summary) is in English; the Chinese originals are kept locally in
  `docs/reference/originals/` (git-ignored). `docs/reference/SETUP_zh.md` removed (README Setup replaces it).
- Decided: diagrams are drawn by beautiful-mermaid (MIT; frontend dev dependency, approved by the team) in our colours.
  Sources and SVGs live in `docs/diagrams/`; documents embed the SVGs, so they show in GitHub and in VS Code without an
  extension. `npm run diagrams` redraws them; CI runs `npm run diagrams:check`.

## 2026-10-19 · Team workflow view

- Decided: teammates change the app only through documents (`SPEC.md`, `docs/`) and, at most, the AI prompts. They do
  not write tests or code; the coding agent does: tests first → code → checks → pull request; a teammate reviews.
- Added: `team.code-workspace` (VS Code view with only README, SPEC, `docs/`, `backend/prompts/`; suggests the Mermaid
  extension), README "Team workflow" (workflow and "which document?" diagrams), `docs/tasks/TEMPLATE.md` (teammates
  fill in what changes and which documents; the agent fills in the tests), `backend/prompts/README.md` (diagram and
  table of where each prompt runs; notes stay out of the prompt files because their text is sent to the model),
  Mermaid diagrams in `docs/README.md` and `docs/ARCHITECTURE.md`, `npm run check`, VS Code "Check before release",
  CI frontend job. AGENTS.md "Team workflow" makes this binding and asks agents to keep the diagrams true.

## 2026-10-19 · Workspace layout (team decision)

- Decided: group the repo by what each part is. Root keeps only `README.md`, `AGENTS.md`, `CLAUDE.md`, `SPEC.md`.
- Moved: all Python into `backend/` (SPEC 12 module names unchanged); `cleaning/` and SPEC's `data/` code into
  `backend/pipeline/` (`data/schema.sql` → `app_schema.sql`); `web/` → `frontend/`; `Dataset/` → `data/raw/`,
  `cleaned/` → `data/cleaned/` (`data/` is git-ignored except its README); project logs → `docs/log/`;
  `AGENTS.team-original.md`, `SETUP_zh.md`, `codex-config/` → `docs/reference/`. Removed Next.js's unused default SVGs.
- New rule (AGENTS.md "Repository layout"): every folder has a README listing each file; adding, moving or deleting a
  file updates it in the same change. AGENTS.md maps old paths used by SPEC, task files and received docs.
- Code: `config.py` derives every path (`REPO`, `DATA_DIR`, `DATASET_DIR`, `CLEANED_DIR`, `APP_DB`, `.env` at the repo
  root); the pipeline reads them from `config`. CI, `.vscode/` and `.claude/launch.json` run from `backend/`.
  The secrets test now scans the whole repo from its root.
- Teammates: after pulling, follow README "Moving from the old layout" once.

## 2026-10-19 · UI feedback round (team)

No new team document; changes asked for directly. Two of them differ from ui_reference and are listed in OPEN_ITEMS #17–18.

- Results: "How they are picked" is one small caption line.
- Dates: the browser's date input follows the OS language (for example a Chinese date order), so every date field uses a small English
  picker (`components/DateField.tsx`, "Oct 14, 2026"); values stay ISO. The current time is read only on click
  (Next.js forbids it during prerender).
- Green for strengths and rises: strength pick card framed green with a green pill (Results, Kit); rising items framed
  green in Survey overview; "Biggest change up" framed green in Score record. `QPill` gains `rise`.
- Business results: green better, yellow no change, red worse, on the chip and on the latest-year value.
- Decision history: compact timeline (thinner bars, smaller labels); the `[` `]` keyboard jump and its hint removed;
  cycle card shows the current goal first and earlier goals small; each earlier decision leads with "What they tried",
  then a shaded "What happened", with follow-ups and "Why this item was chosen" folded.

## 2026-10-19 · Change goal built (SPEC 5.2)

No new team document. Fixes a usability gap: after Set goal the dropdown could be changed but nothing applied it.

- `core/state_machine._change_goal`: asks `SAME_DISCUSSION_QUESTION` first (nothing is written without an answer).
  **Yes** adds a goal row in this cycle, sets `replaced_on` on the old one and marks cards / kit / review_draft
  `needs_review`; the step does not change. **No** writes a `decision` record at step 5, closes the cycle and starts a
  new one with the new goal and a new ranking (as Set goal). Shared `_baseline` helper with Set goal.
  Tests: `test_change_goal_asks_first_and_needs_a_different_metric`, `test_change_goal_yes_keeps_cycle_and_both_goal_rows`,
  `test_change_goal_no_closes_cycle_and_starts_new_one_at_step_1` (SPEC 13 test 8).
- Results, task 1: picking another metric after the goal is set shows "Change goal", then the question with
  "Yes, same discussion" / "No, start a new cycle", or "Keep <current goal>" to undo the pick.

## 2026-10-18 (latest) · ui_reference R, rating removed from P

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md`: section R (clearer steps 1, 2 and 5); section P now says Review keeps only the team's words, **no Good / Fair / Poor rating or any scale** | `docs/reference/ui_reference.md` (replaced) | team decision 2026-10-18 |
| Screens `01`, `02a`–`02c`, `05a`/`05b` (tab 1 / tab 2), `07`; html for Results, Kit, Meeting, Review, History | `docs/design/` | `MeetingCommit.dc.html` and the old `02` / `05a` / `05b` PNGs removed, as in the export |

### Code changes that follow them

- **Rating removed** (reverts the previous entry's change): Review is back to two text boxes; `confirm_review` no longer
  asks for ratings (`both_ratings`, `RATINGS` and their test removed); OPEN_ITEMS #14 removed.
- **Step 1, Results**: "Why these three?" opens by default with the 4-step "How they are picked" line and one row per pick
  (code-built headline and tie line from the ranking's `tied_with` / `decided_by`); the overall line is a card whose
  "Show all 12 items" expands in place into a two-column list by level. Bar button "Plan the meeting".
- **Step 2, Plan the meeting**: one page, clickable 3-part stepper. 1 Choose topics (checkbox cards, length, "Create the kit"
  runs `generate_kit`); 2 Check the kit (side tabs: Agenda, Questions to ask, For you before, Last time on Qxx, Gallup guidance;
  "Regenerate"); 3 Get ready (meeting date, Print kit, notes checklist). The meeting date is kept in the browser and becomes
  step 5's default date.
- **Step 5, Record**: one page with two side tabs (Meeting notes / Commitments) and their status; bar label "Part n of 2".
- Kit content, edit-in-place and the carry-over card still wait for their backend actions (`NotBuilt`).

## 2026-10-18 (later) · ui_reference P and Q, Review design update

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md` with section P (team feedback rating) and Q (several cycles, Demo 1) | `docs/reference/ui_reference.md` (replaced) | P is Demo 0; Q is a Demo 1 concept, not built |
| `07_step7_Fulfill_Review.png`, `Review.dc.html`, `History.dc.html`, new `MultiDashboard` / `MultiOverview` boards and `20_*` / `21_*` PNGs | `docs/design/` | verbatim |

### Code changes that follow them

- Review (step 7): each question gets a Good / Fair / Poor radiogroup above its "In the team's words" box, with the helper
  text from section P; chosen ratings show as chips in "See the evidence side by side". The request body sends
  `rating_did_we_do_it` and `rating_did_it_help`.
- `core/state_machine.py`: `confirm_review` requires both ratings after both answers (`both_ratings`, `RATINGS`);
  `core/messages.py` adds the requirement string. Test: `test_review_needs_both_team_ratings`. Listed in `docs/OPEN_ITEMS.md` #14.
- Section Q is not built (one active cycle per team stays); OPEN_ITEMS #16.

## 2026-10-18 · ui_reference (canvas export 2026-10-18) and screen designs

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| `ui_reference.md` (sections A–O, team decisions 2026-10-18) | `docs/reference/ui_reference.md` (replaced) | section O wins over everything else in the file |
| Screen designs, 13 full-page PNGs + canvas HTML | `docs/design/` (verbatim, synthetic sample data) | layout and wording reference; SPEC wins on behaviour |

### Code changes that follow them

**UI (`web/`)**
- Tokens: Source Sans 3 + Newsreader, page `#F2F3F1`, white cards (radius 10), one change rule (green rose, yellow small fall
  or no change, red decline flag), neutral Q pills (red only for a decline flag), percentile bands as plain text.
- Shared pieces in `components/ui.tsx`: `PageHeader` ("Step N of 7 · Phase" pill), numbered `TaskCard` ("Do this now" / Done),
  fixed charcoal `ActionBar` with exactly one filled green button, `ChangeChip`, `BizChip`, `QPill`, `Ring` (counts only),
  `Sparkline`; charts in `components/charts.tsx`.
- Sidebar: two-level stepper, 4 phases / 7 steps; steps 3 and 4 shown with "Soon" and never linked (O.2).
- Screens: Dashboard (next-step banner, "This cycle at a glance", item over time), new Survey overview (5 default panels,
  item picker, favourite view), Results (two tasks, three cards, no 12-item table, O.4), Kit (linked items, agenda, team
  questions slot), Meeting split into Meeting notes / Commitments tabs (H; .txt upload read in the browser), new Track (6),
  Review without the tracker's content (M), Score record (what-to-notice cards, collapsible levels, jump row, E),
  Decision history (summary tiles, timeline, jump bar with `[` `]`).
- Favourite view is kept in the browser for the single demo user; the `user_preferences` table is a SPEC addition still to confirm.

**API**
- `/api/teams/{id}/scores` KPI values now carry `change` (display units, "pts" for rates) and `verdict`
  (better / worse / same), computed with Decimal so the UI never computes it. Test: `test_scores_kpi_change_and_verdict`.

**Not built (backend actions still `NotBuilt`)**: kit content, organized notes, commitments, Track statuses and reminders,
carry-over card (I), review statuses. Those screens show their layout with empty states and never invent sample data.

## 2026-10-14 · Cleaned layer v1.0, ui_reference v2, build manual

### Documents received

| document | where in the repo | status |
| --- | --- | --- |
| Cleaned layer design v1.0, final (@Jessie) | `docs/data/cleaned_layer_v1.0.md` (verbatim; translated to English 2026-10-19) | final; supersedes "Cleaned Layer Design and Cleaning Rules v0.1" and "Star Schema and SQL Concepts v0.2" |
| `ui_reference.md` v2 (team design canvas) | `docs/reference/ui_reference.md` (replaced) | the only file that changed in `gallup-codex-starter` (3) / `.zip` (2) |
| Team Agent Demo build manual, PDF (13 p.) | `docs/reference/build_manual.md` (summary) | PDF not committed: 11.6 MB, and the manual warns its screenshots may contain the key |

### Code changes that follow them

**Data (cleaned layer v1.0)**
- New `cleaning/` pipeline exactly as the doc names it: `01_clean.py`, `02_clean_schema.sql`, `03_star.sql`, `04_agg.sql`,
  `05_agent_extract.sql`, `checks.py`, `run_all.py`. Outputs in `cleaned/` (git-ignored): `engagement_clean.sqlite`,
  `agent_readonly.sqlite`, `cleaning_log.csv`, `csv/`.
- `checks.py` passes every number in the doc: cleaning log 731 (222 dates, 509 names); dim_team 38, dim_survey_period 3,
  dim_q12_item 12, dim_action 100, fact_survey_response 3,691, fact_survey_answer 43,346, fact_team_period 114,
  fact_action_followup 138, agg_team_item_means 1,368 (1,272 reportable), agg_team_hierarchy_means 570 (530),
  agg_team_engagement_outcomes 114, agg_team_composition 447; agent DB without personal columns, minimum n ≥ 5.
- `data/build_app_db.py` now runs the pipeline and builds `app.db` from `cleaned/engagement_clean.sqlite`. Its own copy of
  the cleaning rules was removed, so the rules live in one place. Every app.db table is byte-identical to the previous build.
- The app still never reads `agent_readonly.sqlite` or row-level data: agents receive inputs from code (AGENTS rule 3).

**UI (ui_reference v2)**
- Tokens: page #F7F7F5, ink #242729, action green #007A3D, brand #009C4E, bands per the table; Libre Franklin + Newsreader;
  radius 8/12; borders, no shadows. Replaces the earlier Apple-style palette (the apple-design skill stays for interaction only).
- One task per screen: "STEP N OF 4", task title, one sentence; sticky bottom bar with one primary action.
- Folded sections closed by default: Why these three?, See all 12 items, Before the meeting, Gallup guidance, Last time on Qxx,
  What the team said, See the evidence side by side, Summary for the record.
- No right-hand panel: "Ask the assistant" opens a drawer from the top bar.
- Sidebar labels are verbs (Dashboard, Read results, Prepare, Record decisions, Review, Score record, Decision history),
  white with a green bar on the current item; below 768 px it becomes a top bar.
- Dashboard = your next step + three numbers + one chart; need levels moved to Score record (with Download CSV).
- Decline badge says "Dropped 0.17"; async buttons show a spinner and "…ing" text; inline SVG icons, no glyph icons; skip link.
- Demo 0 scope from the manual: Change goal, Adjust the plan and Reschedule review buttons removed from the screens;
  next-step choices (Keep going, New focus) appear only after Confirm review.

**Build manual**
- Item 08: the key is read from `GW_AZURE_OPENAI_KEY`, with SPEC's `AZURE_OPENAI_API_KEY` as fallback.
- First review date defaults to meeting date + `REVIEW_DEFAULT_DAYS` on the server (SPEC 6.5).
- Items 01–09 are tracked in `docs/OPEN_ITEMS.md`; item 01 conflicts with the task file (see there).

### Tests

85 passed (new: `tests/test_cleaning.py`, first-review-date default). Browser: dashboard, results with goal, why-these-three,
kit with assistant drawer and "Last time on Q07", 375 px layout without horizontal scroll.

## 2026-10-14 · Earlier the same day

See `docs/PROGRESS.md` for the skeleton, the SPEC conformance pass and the bug hunt (database lock, duplicate cycles).
