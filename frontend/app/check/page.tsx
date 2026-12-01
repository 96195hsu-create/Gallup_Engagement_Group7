"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Brand } from "@/components/Brand";
import { Button, Card, QPill } from "@/components/ui";
import { api, errorText, type TeamCheck } from "@/lib/api";

// the review's two questions, 1 to 5 as in the survey (user 2026-11-30, OPEN_ITEMS #109); the team agrees on the statuses
// in the meeting, so they are not asked here
const QUESTIONS: [string, string][] = [
  ["did_we_do_it", "We did what we said we would do."],
  ["did_it_help", "It made a difference."],
];

export default function CheckPage() {
  return (
    <Suspense fallback={null}>
      <TeamCheckPage />
    </Suspense>
  );
}

/** The team check at the review: what a team member sees. No sign-in, no name; nothing they answered is shown back.
 *  Opened from step 7 with ?team=… (the app shows it without its sidebar). */
function TeamCheckPage() {
  const params = useSearchParams();
  const team = params.get("team") ?? "";
  const cycle = params.get("cycle"); // SPEC 15.1: the link names its cycle
  const [check, setCheck] = useState<TeamCheck | null>(null);
  const [overall, setOverall] = useState<Record<string, string>>({});
  const [done, setDone] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (team)
      api
        .check(team, cycle)
        .then(setCheck)
        .catch((e) => setMessage(errorText(e)));
  }, [team, cycle]);

  async function submit() {
    if (busy) return;
    if (QUESTIONS.some(([q]) => !overall[q])) {
      setMessage("Choose 1 to 5 for each question.");
      return;
    }
    setBusy(true);
    try {
      const r = await api.answerCheck(team, overall, cycle);
      if (r.ok) setDone(true);
      else setMessage(r.message ?? "");
    } catch (e) {
      setMessage(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-[640px] px-4 py-10">
      <Brand />
      <p className="t-small mt-6 text-muted">Team check</p>
      <h1 className="t-title mt-1">{check?.team_name ?? "Team check"}</h1>
      <p className="mt-2">
        Two questions, one minute, anonymous. Your manager sees only the average, after closing the survey and only if 4 or more people answered.
      </p>
      <Card className="mt-6 p-6">
        {!check ? (
          <p className="text-muted">{message || "Loading…"}</p>
        ) : done ? (
          <p className="">Thank you. Your answer is in. You can close this page.</p>
        ) : !check.open ? (
          <p className="">This check is closed.</p>
        ) : (
          <>
            {check.commitments.length > 0 && (
              <div className="rounded-lg bg-soft px-4 py-3">
                <p className="font-semibold">What we agreed</p>
                <ul className="mt-2 space-y-1.5">
                  {check.commitments.map((c) => (
                    <li key={c.commitment_id} className="flex items-start gap-2">
                      {c.item_id && <QPill id={c.item_id} size="sm" />}
                      {c.text}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="mt-6 space-y-6">
              {QUESTIONS.map(([q, label]) => (
                <fieldset key={q}>
                  <legend className="text-[1.125rem] font-semibold">{label}</legend>
                  <div className="mt-3 grid grid-cols-5 gap-2">
                    {["1", "2", "3", "4", "5"].map((a) => {
                      const on = overall[q] === a;
                      return (
                        <label key={a} className={`press flex min-h-14 cursor-pointer items-center justify-center rounded-lg border-2 text-[1.25rem] font-bold focus-within:ring-2 focus-within:ring-brand ${on ? "border-brand bg-brand text-white" : "border-line bg-surface hover:bg-soft"}`}>
                          <input type="radio" name={q} checked={on} onChange={() => setOverall({ ...overall, [q]: a })} className="sr-only" />
                          {a}
                        </label>
                      );
                    })}
                  </div>
                  <p className="mt-1.5 flex justify-between">
                    <span>Strongly disagree</span>
                    <span>Strongly agree</span>
                  </p>
                </fieldset>
              ))}
            </div>
            {message && (
              <p role="status" className="t-small mt-4 rounded-lg bg-fall-bg px-3 py-2">
                {message}
              </p>
            )}
            <div className="mt-6">
              <Button variant="primary" busy={busy} busyLabel="Sending…" onClick={submit}>
                Send my answer
              </Button>
            </div>
            <p className="t-small mt-4 text-muted">Synthetic demo: answers stay in this app.</p>
          </>
        )}
      </Card>
    </div>
  );
}
