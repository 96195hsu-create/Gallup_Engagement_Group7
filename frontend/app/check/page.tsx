"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Brand } from "@/components/Brand";
import { Button, Card, QPill } from "@/components/ui";
import { api, errorText, type TeamCheck } from "@/lib/api";

const CHOICES: [string, string][] = [
  ["done", "Done"],
  ["in_progress", "In progress"],
  ["not_started", "Not started"],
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
  const [answers, setAnswers] = useState<Record<string, string>>({});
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
    setBusy(true);
    try {
      const r = await api.answerCheck(team, answers, cycle);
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
      <h1 className="t-section mt-1 text-[1.75rem]">{check?.team_name ?? "Team check"}</h1>
      <p className="mt-2 text-muted">
        How far did we get with what we agreed? Anonymous: your name, the time and the order of answers are not stored. Your manager sees the counts only
        once 4 or more people have answered.
      </p>
      <Card className="mt-6 p-6">
        {!check ? (
          <p className="text-muted">{message || "Loading…"}</p>
        ) : done ? (
          <p className="text-[1.0625rem]">Thank you. Your answer is in. You can close this page.</p>
        ) : !check.open ? (
          <p className="text-[1.0625rem]">This check is closed.</p>
        ) : (
          <>
            <ul className="space-y-4">
              {check.commitments.map((c) => (
                <li key={c.commitment_id}>
                  <fieldset>
                    <legend className="flex flex-wrap items-center gap-2 font-semibold">
                      {c.item_id && <QPill id={c.item_id} size="sm" />}
                      {c.text}
                    </legend>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {CHOICES.map(([value, label]) => {
                        const on = answers[String(c.commitment_id)] === value;
                        return (
                          <label
                            key={value}
                            className={`press cursor-pointer rounded-full border px-3 py-1 ${on ? "border-brand bg-tint font-semibold text-action" : "border-line"}`}
                          >
                            <input
                              type="radio"
                              name={`c${c.commitment_id}`}
                              checked={on}
                              onChange={() => setAnswers({ ...answers, [String(c.commitment_id)]: value })}
                              className="sr-only"
                            />
                            {label}
                          </label>
                        );
                      })}
                    </div>
                  </fieldset>
                </li>
              ))}
            </ul>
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
