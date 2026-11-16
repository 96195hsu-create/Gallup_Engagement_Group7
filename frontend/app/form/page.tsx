"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Brand } from "@/components/Brand";
import { Button, Card, QPill } from "@/components/ui";
import { api, errorText, type TeamForm } from "@/lib/api";

export default function FormPage() {
  return (
    <Suspense fallback={null}>
      <TeamFormPage />
    </Suspense>
  );
}

/** The team's anonymous pre-meeting form (SPEC 15.2): what a team member sees. No sign-in, no name, and nothing they
 *  answered is shown back. Opened from step 4 with ?team=… (the app shows it without its sidebar). */
function TeamFormPage() {
  const params = useSearchParams();
  const team = params.get("team") ?? "";
  const cycle = params.get("cycle"); // SPEC 15.1: the link names its cycle
  const [form, setForm] = useState<TeamForm | null>(null);
  const [vote, setVote] = useState<string | null>(null);
  const [questions, setQuestions] = useState(["", "", ""]);
  const [done, setDone] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (team)
      api
        .form(team, cycle)
        .then(setForm)
        .catch((e) => setMessage(errorText(e)));
  }, [team, cycle]);

  async function submit() {
    if (busy) return;
    setBusy(true);
    try {
      const r = await api.answerForm(
        team,
        vote,
        questions.filter((q) => q.trim()),
        cycle,
      );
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
      <p className="t-small mt-6 text-muted">Pre-meeting questions</p>
      <h1 className="t-section mt-1 text-[1.75rem]">{form?.team_name ?? "Team form"}</h1>
      <p className="mt-2 text-muted">
        Anonymous: your name, the time and the order of answers are not stored. Your manager sees answers only once {form?.min_n ?? 4} or more people have
        answered.
      </p>
      <Card className="mt-6 p-6">
        {!form ? (
          <p className="text-muted">{message || "Loading…"}</p>
        ) : done ? (
          <p className="text-[1.0625rem]">Thank you. Your answer is in. You can close this page.</p>
        ) : !form.open ? (
          <p className="text-[1.0625rem]">This form is closed.</p>
        ) : (
          <>
            <fieldset>
              <legend className="font-semibold">Which topic should the meeting start with?</legend>
              <div className="mt-3 space-y-2">
                {form.options.map((o) => (
                  <label
                    key={o.item_id}
                    className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 ${vote === o.item_id ? "border-brand bg-tint/40" : "border-line"}`}
                  >
                    <input
                      type="radio"
                      name="vote"
                      checked={vote === o.item_id}
                      onChange={() => setVote(o.item_id)}
                      className="mt-1 h-4 min-h-0 w-4 accent-[var(--brand)]"
                    />
                    <span>
                      <QPill id={o.item_id} size="sm" /> <span className="font-semibold">{o.short_name}</span>
                      <span className="voice mt-1 block">{o.text}</span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
            <fieldset className="mt-6">
              <legend className="font-semibold">Questions you want to raise (optional, up to {form.max_questions})</legend>
              <div className="mt-3 space-y-2">
                {questions.map((q, i) => (
                  <input
                    key={i}
                    value={q}
                    maxLength={300}
                    onChange={(e) => setQuestions(questions.map((x, j) => (j === i ? e.target.value : x)))}
                    placeholder="Write a question for the team conversation"
                    aria-label={`Question ${i + 1}`}
                    className="min-h-11 w-full px-3"
                  />
                ))}
              </div>
            </fieldset>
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
            <p className="t-small mt-4 text-muted">Closes {form.closes_at}. Synthetic demo: answers stay in this app.</p>
          </>
        )}
      </Card>
    </div>
  );
}
