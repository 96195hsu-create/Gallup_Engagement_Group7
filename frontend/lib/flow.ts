// Page rules for the seven steps, in one place (docs/USER_GUIDE.md "Moving between steps").
// The back end checks every action (SPEC 5.2, 5.3); these rules make the screens say the same thing up front:
// a step opens only when the work before it exists, and a step becomes read-only once a later record is confirmed.
//
// cycles.step (internal, Demo 0 numbering, spec/OPEN_ITEMS.md #46):
//   0 no goal · 1 goal set (cards) · 2 kit created · 3 notes organized · 4 meeting record confirmed · 5 review confirmed

export type Screen = 1 | 2 | 3 | 4 | 5 | 6 | 7;

type Rule = {
  opensAt: number; // the screen can be used from this internal step on
  locked: string; // shown instead of the page before that
  lockedGoTo: Screen; // where the "Go to" button leads
  readOnlyFrom: number | null; // from this internal step on, the page shows what was decided and has no action buttons
  readOnly: string;
};

export const FLOW: Record<Screen, Rule> = {
  1: { opensAt: 0, locked: "", lockedGoTo: 1, readOnlyFrom: null, readOnly: "" },
  2: {
    opensAt: 1,
    locked: "Set a business goal in step 1 first. The kit is built from this cycle's three items.",
    lockedGoTo: 1,
    readOnlyFrom: 4,
    readOnly: "The meeting is recorded, so the kit stays as it was used. You can still read and print it.",
  },
  3: {
    opensAt: 2,
    locked: "Create the conversation kit in step 2 first. The invitation uses its meeting length.",
    lockedGoTo: 2,
    readOnlyFrom: 4,
    readOnly: "The meeting is recorded, so the invitation is closed.",
  },
  4: {
    opensAt: 2,
    locked: "Create the conversation kit in step 2 first. The team's questions are added to it.",
    lockedGoTo: 2,
    readOnlyFrom: 4,
    readOnly: "The meeting is recorded, so the form is closed.",
  },
  5: {
    opensAt: 1,
    locked: "Set a business goal in step 1 first. Commitments link to this cycle's items.",
    lockedGoTo: 1,
    readOnlyFrom: 4,
    readOnly: "This meeting record is confirmed and cannot be edited. Track the commitments in step 6.",
  },
  6: {
    opensAt: 4,
    locked: "Confirm the meeting record in step 5 first. Tracking starts with the confirmed commitments.",
    lockedGoTo: 5,
    readOnlyFrom: 5,
    readOnly: "The review is confirmed, so these statuses are final for this cycle.",
  },
  7: {
    opensAt: 4,
    locked: "Confirm the meeting record in step 5 first. The review checks the confirmed commitments.",
    lockedGoTo: 5,
    readOnlyFrom: 5,
    readOnly: "This review is confirmed and read-only. Choose what next at the top of the page.",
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

export const isOpen = (screen: Screen, step: number) => step >= FLOW[screen].opensAt;
export const isReadOnly = (screen: Screen, step: number) => FLOW[screen].readOnlyFrom !== null && step >= FLOW[screen].readOnlyFrom!;
