// Page rules for the seven steps, in one place (spec/tasks/07_STRICT_FLOW.md, docs/USER_GUIDE.md "Moving between steps").
// The back end enforces the same order on every action (core/state_machine.py); these rules make the screens say it up
// front. A step not reached yet is a preview only. The current step can be changed. A finished step is read-only, with
// an Edit button when changing it is possible; the steps after it then wait until it is confirmed again.
//
// stage (core/state_machine.stage):
//   0 no goal · 1 goal set · 2 kit created · 3 notes organized · 4 tracking · 5 review open · 6 review confirmed

export type Screen = 1 | 2 | 3 | 4 | 5 | 6 | 7;

type Rule = {
  opensAt: number; // the screen can be used from this stage on
  locked: string; // why it is not open yet
  lockedGoTo: Screen; // where the "Go to" button leads
  does: string; // what the step is for, shown on its preview
  readOnlyFrom: number | null; // from this stage on, the page shows what was decided and has no action buttons
  readOnly: string;
  edit?: { label: string; action?: string; confirm?: string }; // action and confirm: Edit moves the cycle back to this step
};

export const FLOW: Record<Screen, Rule> = {
  1: { opensAt: 0, locked: "", lockedGoTo: 1, does: "", readOnlyFrom: null, readOnly: "" },
  2: {
    opensAt: 1,
    locked: "Set a business goal in Read the results first. The kit is built from this cycle's three items.",
    lockedGoTo: 1,
    does: "Pick the topics and the meeting length, then get an agenda and questions for the team conversation.",
    readOnlyFrom: 3,
    readOnly: "The meeting notes are organized, so the kit stays as the meeting used it. You can still read and print it.",
    edit: { label: "Edit the kit" },
  },
  3: {
    opensAt: 2,
    locked: "Create the conversation kit in Plan the meeting first. The invitation uses its meeting length.",
    lockedGoTo: 2,
    does: "Optional. Pick a time and send a short invitation from your own email app, with the meeting for your calendar.",
    readOnlyFrom: 4,
    readOnly: "The meeting is recorded, so the invitation is closed.",
  },
  4: {
    opensAt: 2,
    locked: "Create the conversation kit in Plan the meeting first. The team's questions are added to it.",
    lockedGoTo: 2,
    does: "Optional. Ask the team anonymously which topic to start with and what they want to raise.",
    readOnlyFrom: 4,
    readOnly: "The meeting is recorded, so the form is closed.",
  },
  5: {
    opensAt: 2,
    locked: "Create the conversation kit in Plan the meeting first, then hold the meeting.",
    lockedGoTo: 2,
    does: "After the meeting, add your notes and check who does what by when. Confirming makes it the meeting record.",
    readOnlyFrom: 4,
    readOnly: "This meeting record is confirmed. Track the commitments in Track actions.",
    edit: { label: "Edit the meeting record", action: "edit_meeting", confirm: "EDIT_MEETING_CONFIRM" },
  },
  6: {
    opensAt: 4,
    locked: "Confirm the meeting record in Record what was agreed first. Tracking starts with the confirmed commitments.",
    lockedGoTo: 5,
    does: "Keep each commitment's status current and see the reminders owners would get.",
    readOnlyFrom: 5,
    readOnly: "The review has started, so these statuses stay as they are.",
    edit: { label: "Edit the statuses", action: "edit_tracking", confirm: "EDIT_TRACKING_CONFIRM" },
  },
  7: {
    opensAt: 5,
    locked: "Open the review from Track actions first. It starts from the statuses tracked there.",
    lockedGoTo: 6,
    does: "With the team, confirm each status and record two answers. Then choose how the cycle continues.",
    readOnlyFrom: 6,
    readOnly: "This review is confirmed. Finish this cycle or keep going with the buttons at the bottom.",
    edit: { label: "Edit the review", action: "edit_review", confirm: "EDIT_REVIEW_CONFIRM" },
  },
};

export const HREF: Record<Screen, string> = { 1: "/results", 2: "/kit", 3: "/invite", 4: "/input", 5: "/meeting", 6: "/track", 7: "/review" };
export const NAME: Record<Screen, string> = {
  1: "Read the results",
  2: "Plan the meeting",
  3: "Invite the team",
  4: "Gather input",
  5: "Record what was agreed",
  6: "Track actions",
  7: "Review and decide",
};

export const isOpen = (screen: Screen, stage: number) => stage >= FLOW[screen].opensAt;
// While a confirmed meeting record is being edited, the steps that fed it stay closed
export const isReadOnly = (screen: Screen, stage: number, reopenedFrom: number | null) =>
  (FLOW[screen].readOnlyFrom !== null && stage >= FLOW[screen].readOnlyFrom!) || (reopenedFrom !== null && screen < 5);
/** The step the cycle waits on. */
export const currentScreen = (stage: number) => ([1, 1, 2, 5, 6, 7, 7] as Screen[])[stage] ?? 1;
