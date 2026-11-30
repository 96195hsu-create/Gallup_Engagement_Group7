// Per-viewer conveniences kept in this browser (drafts, a chosen meeting date). Never records:
// nothing here is saved until the matching SPEC action confirms it. Storage may be blocked, so reads fall back.

export function readLocal(key: string): string {
  try {
    return localStorage.getItem(key) ?? "";
  } catch {
    return "";
  }
}

export function writeLocal(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {}
}

export const NOTES_KEY = (team: string) => `sota.notes.${team}`;
export const MEETING_DATE_KEY = (team: string) => `sota.meetingDate.${team}`;
export const SIDEBAR_FOLDED_KEY = "sota.sidebarFolded";
export const READY_KEY = (team: string) => `sota.ready.${team}`;
