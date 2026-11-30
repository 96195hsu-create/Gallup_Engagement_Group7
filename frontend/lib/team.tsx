"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { api, ApiError, type Messages, type Team, type TeamState } from "./api";

const DEFAULT_TEAM = "T006"; // showcase team candidate (spec/OPEN_ITEMS.md)
const STORAGE_KEY = "sota.team";
const CHANGE_EVENT = "sota-team-change";
const OFFLINE = "Can't reach the app server. Start it, then reload this page.";

// The selected team is a per-viewer convenience kept in localStorage, with an in-memory
// fallback when storage is blocked.
let memoryTeam = DEFAULT_TEAM;

function readTeam(): string {
  try {
    return localStorage.getItem(STORAGE_KEY) ?? memoryTeam;
  } catch {
    return memoryTeam;
  }
}

function subscribe(cb: () => void) {
  window.addEventListener("storage", cb);
  window.addEventListener(CHANGE_EVENT, cb);
  return () => {
    window.removeEventListener("storage", cb);
    window.removeEventListener(CHANGE_EVENT, cb);
  };
}

interface TeamCtx {
  teams: Team[];
  teamId: string;
  setTeamId: (id: string) => void;
  state: TeamState | null;
  refresh: () => Promise<void>;
  version: number; // bumps after every data-changing action so pages refetch
  error: string | null;
  m: (key: string) => string; // SPEC 6.3 fixed message, word for word (from the backend)
  minN: number | null; // MIN_N from the backend (task 03 A1); null until loaded
  lineMax: number; // most items a line chart may hold (backend LINE_MAX_ITEMS)
  maxCharts: number; // most charts shown at once on Survey overview (backend MAX_CHARTS)
  // Unsaved edits on the current page (steps 5 and 7). Leaving the page or switching team asks first.
  setUnsaved: (unsaved: boolean) => void;
  confirmLeave: () => boolean;
}

const PUBLIC_PAGES = ["/login", "/form", "/check"];
const LEAVE = "You have changes on this page that are not saved. Leave without saving?";

const Ctx = createContext<TeamCtx | null>(null);

export function TeamProvider({ children }: { children: React.ReactNode }) {
  const teamId = useSyncExternalStore(subscribe, readTeam, () => DEFAULT_TEAM);
  const [teams, setTeams] = useState<Team[]>([]);
  const [state, setState] = useState<TeamState | null>(null);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [messages, setMessages] = useState<Messages>({});
  const [minN, setMinN] = useState<number | null>(null);
  const [lineMax, setLineMax] = useState(5);
  const [maxCharts, setMaxCharts] = useState(3);
  const [unsaved, setUnsaved] = useState(false);
  const confirmLeave = useCallback(() => !unsaved || window.confirm(LEAVE), [unsaved]);
  useEffect(() => {
    if (!unsaved) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault(); // browser's own "leave site?" dialog
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [unsaved]);

  useEffect(() => {
    api
      .teams()
      .then(setTeams)
      .catch((e) => {
        // sign-in (judges' feedback): a manager signs in first; team members' pages need no sign-in
        // a full load (not router.push): the provider must start again without the old session
        if (e instanceof ApiError && e.status === 401 && !PUBLIC_PAGES.includes(window.location.pathname)) {
          const here = window.location.pathname + window.location.search + window.location.hash;
          window.location.assign(here === "/" ? "/login" : `/login?next=${encodeURIComponent(here)}`);
        } else setError(OFFLINE);
      });
    api
      .messages()
      .then((r) => {
        setMessages(r.messages);
        setMinN(r.min_n);
        setLineMax(r.line_max_items);
        setMaxCharts(r.max_charts);
      })
      .catch(() => undefined);
  }, []);
  const m = useCallback((key: string) => messages[key] ?? "", [messages]);

  // the newest request wins: a slower answer for the team shown before must not replace this one's (2026-11-30)
  const asked = useRef(0);
  const load = useCallback((id: string) => {
    const mine = ++asked.current;
    return api
      .state(id)
      .then((s) => {
        if (mine !== asked.current) return;
        setState(s);
        setVersion((v) => v + 1);
        setError(null);
      })
      .catch(() => {
        if (mine === asked.current) setError(OFFLINE);
      });
  }, []);

  useEffect(() => {
    load(teamId);
  }, [teamId, load]);

  const refresh = useCallback(() => load(teamId), [teamId, load]);

  // a team this manager may not see (left in this browser by another account) gives way to their first team
  useEffect(() => {
    if (teams.length && !teams.some((t) => t.team_id === teamId)) {
      memoryTeam = teams[0].team_id;
      try {
        localStorage.setItem(STORAGE_KEY, teams[0].team_id);
      } catch {}
      window.dispatchEvent(new Event(CHANGE_EVENT));
    }
  }, [teams, teamId]);

  // a link from the manager's calendar names its team (?team=T006): open that one, once, if the account may see it
  useEffect(() => {
    if (!teams.length || PUBLIC_PAGES.includes(window.location.pathname)) return;
    const url = new URL(window.location.href);
    const asked = url.searchParams.get("team");
    if (!asked) return;
    url.searchParams.delete("team");
    window.history.replaceState(window.history.state, "", url);
    if (!teams.some((t) => t.team_id === asked)) return;
    memoryTeam = asked;
    try {
      localStorage.setItem(STORAGE_KEY, asked);
    } catch {}
    window.dispatchEvent(new Event(CHANGE_EVENT));
  }, [teams]);

  const setTeamId = (id: string) => {
    setUnsaved(false);
    memoryTeam = id;
    try {
      localStorage.setItem(STORAGE_KEY, id);
    } catch {}
    window.dispatchEvent(new Event(CHANGE_EVENT));
  };

  return <Ctx.Provider value={{ teams, teamId, setTeamId, state, refresh, version, error, m, minN, lineMax, maxCharts, setUnsaved, confirmLeave }}>{children}</Ctx.Provider>;
}

export function useTeam(): TeamCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useTeam outside TeamProvider");
  return ctx;
}
