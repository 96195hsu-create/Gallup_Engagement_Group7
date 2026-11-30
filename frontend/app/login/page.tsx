"use client";

import { useEffect, useState } from "react";
import { Brand } from "@/components/Brand";
import { Card } from "@/components/ui";
import { api, errorText } from "@/lib/api";

/** The page a calendar link asked for before signing in; only a page of this app. */
function backTo(): string {
  const next = new URLSearchParams(window.location.search).get("next") ?? "";
  return /^\/[a-z]*(\?[\w=&-]*)?(#[\w-]+)?$/.test(next) && !next.startsWith("/login") ? next : "/";
}

/** Sign-in (judges' feedback, 2026-11-16): each manager sees only their own team. Demo accounts, no passwords: one
 *  manager account per team, and a demo presenter who can switch between all teams. */
export default function LoginPage() {
  const [accounts, setAccounts] = useState<{ account_id: string; name: string }[]>([]);
  const [find, setFind] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    api
      .accounts()
      .then(setAccounts)
      .catch((e) => setMessage(errorText(e)));
  }, []);

  async function signIn(id: string) {
    try {
      await api.login(id);
      // a full load (not router.push), so the team provider reads the new session
      window.location.assign(backTo());
    } catch (e) {
      setMessage(errorText(e));
    }
  }

  const shown = accounts.filter((a) => a.name.toLowerCase().includes(find.trim().toLowerCase()));
  return (
    <div className="mx-auto w-full max-w-[560px] px-4 py-10">
      <Brand />
      <h1 className="t-title mt-6">Sign in</h1>
      <p className="mt-2 text-muted">Each manager sees only their own team. This demo uses ready-made accounts, so there is no password.</p>
      <Card className="mt-6 p-6">
        <input
          value={find}
          onChange={(e) => setFind(e.target.value)}
          placeholder="Find your team"
          aria-label="Find your team"
          className="min-h-11 w-full px-3"
        />
        {message && (
          <p role="status" className="t-small mt-3 rounded-lg bg-fall-bg px-3 py-2">
            {message}
          </p>
        )}
        <ul className="mt-4 max-h-[50vh] space-y-1.5 overflow-y-auto">
          {shown.map((a) => (
            <li key={a.account_id}>
              <button
                type="button"
                onClick={() => signIn(a.account_id)}
                className={`press w-full cursor-pointer rounded-lg border px-4 py-2.5 text-left hover:bg-soft ${a.account_id === "demo" ? "border-brand font-semibold" : "border-line"}`}
              >
                {a.name}
                {a.account_id === "demo" && <span className="t-small ml-2 font-normal text-muted">all teams, for the presentation</span>}
              </button>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
