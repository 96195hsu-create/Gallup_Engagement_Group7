# Design reference (exported from the team canvas, 2026-10-18)

> **Status, December 2026:** kept as the starting designs. The app was built with Next.js, not Streamlit, and the screens
> marked "Demo 1 concept" are built too.

| file | screen | in Demo 0? |
| --- | --- | --- |
| 01_step1_Learn_Results | Step 1 · Learn: read the results ("Why these three?" and "Show all 12 items" expand in place) | yes |
| 02a_step2_Meet_Plan_1_ChooseTopics | Step 2 · Meet: plan the meeting, part 1 of 3 (choose topics) | yes |
| 02b_step2_Meet_Plan_2_CheckKit | Step 2, part 2 of 3: check the kit (side tabs, edit in place) | yes |
| 02c_step2_Meet_Plan_3_GetReady | Step 2, part 3 of 3: get ready | yes |
| 03_step3_Invite_DEMO1_concept | Step 3 · Invite the team | no, Demo 1 concept |
| 04_step4_GatherInput_DEMO1_concept | Step 4 · Gather input before the meeting | no, Demo 1 concept |
| 05a_step5_Commit_tab1_MeetingNotes | Step 5 · Commit, one page, side tab 1: meeting notes (type, paste or upload) | yes |
| 05b_step5_Commit_tab2_Commitments | Step 5, side tab 2: commitments and Confirm meeting record | yes |
| 06_step6_Fulfill_Track | Step 6 · Fulfill: track actions (in-app only) | yes |
| 07_step7_Fulfill_Review | Step 7 · Fulfill: review and decide with the team | yes |
| 10_Dashboard_home | Home dashboard | yes |
| 11_SurveyOverview_default | Survey overview, default 5 panels | yes |
| 12_SurveyOverview_favourite | Survey overview after sign-in with a saved favourite | yes |
| 13_ScoreRecord | Score record | yes |
| 14_DecisionHistory | Decision history | yes |
| 20_Dashboard_multicycle_DEMO1_concept | Dashboard with several cycles, one per question | no, Demo 1 concept |
| 21_SurveyOverview_multicycle_DEMO1_concept | Survey overview: which cycle each question is in | no, Demo 1 concept |

All data in the images is synthetic sample data. Build with Streamlit; match the layout, wording, colours and hierarchy, not pixel for pixel. Where the images and `docs/SPEC.md` disagree on behaviour, SPEC wins; where they disagree on look and layout, the images and `ui_reference.md` win.

The `html/` files for Results, Kit and Meeting are interactive canvas files: their `Component` class shows which state each control changes. Build the same behaviour with `st.session_state` (no page reloads, no navigation between the parts of one step).
