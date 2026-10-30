import { QPill, Tag, TaskCard } from "./ui";

// What each step holds, shown while it is not open yet (components/flow.tsx LockedStep). Example content, fixed here:
// never this team's data, and the example sentences are not Gallup's.

function Row({ left, children }: { left: React.ReactNode; children: React.ReactNode }) {
  return (
    <li className="flex items-center gap-4 border-b border-line py-2.5 last:border-0">
      <span className="w-20 shrink-0 font-semibold tabular-nums">{left}</span>
      <span className="min-w-0 flex-1">{children}</span>
    </li>
  );
}

function Commitment({ item, text, meta, status }: { item: string; text: string; meta: string; status?: string }) {
  return (
    <li className="rounded-lg border border-line p-3">
      <p className="flex flex-wrap items-center gap-2">
        <QPill id={item} size="sm" />
        <span className="font-semibold">{text}</span>
        {status && <span className="ml-auto"><Tag tone="green">{status}</Tag></span>}
      </p>
      <p className="t-small mt-1 text-muted">{meta}</p>
    </li>
  );
}

function Plan() {
  return (
    <>
      <TaskCard n={1} title="What should the meeting cover?">
        <div className="grid gap-3 md:grid-cols-2">
          <p className="rounded-lg border border-line p-3">
            <QPill id="Q12" size="sm" rise /> <span className="t-small text-muted">Strength · always included, discussed first</span>
          </p>
          <p className="rounded-lg border border-line p-3">
            <QPill id="Q07" size="sm" /> <span className="t-small text-muted">Opportunity · tick one or two</span>
          </p>
        </div>
      </TaskCard>
      <TaskCard n={2} title="Check the kit" aside={<Tag>30 min</Tag>}>
        <ul>
          <Row left="5 min">Open the conversation and share the results</Row>
          <Row left="10 min">Start from what works well</Row>
          <Row left="15 min">Talk through one opportunity and agree on actions</Row>
        </ul>
        <p className="t-small mt-3 text-muted">Also here: questions to ask with their sources, “For you, before”, “Last time on…” and guidance.</p>
      </TaskCard>
      <TaskCard n={3} title="Get ready for the meeting">
        <p>Pick the date, invite the team (optional), ask for questions (optional), print the kit.</p>
      </TaskCard>
    </>
  );
}

function Invite() {
  return (
    <>
      <TaskCard n={1} title="When and where" aside={<Tag tone="green">64 of 72 people are free</Tag>}>
        <p className="font-semibold">Tuesday at 10:00 · 30 minutes · Room 4</p>
      </TaskCard>
      <TaskCard n={2} title="The invitation">
        <p className="voice">Hello team, let’s meet for 30 minutes to talk about how we work together and what we want to try next.</p>
        <p className="t-small mt-3 text-muted">Holds the date, time and length only: never survey numbers.</p>
      </TaskCard>
      <TaskCard n={3} title="Replies">
        <p>40 accepted · 6 maybe · 8 declined · 18 no reply, with a Remind button</p>
      </TaskCard>
    </>
  );
}

function Input() {
  return (
    <>
      <TaskCard n={1} title="Open the team’s form">
        <p>A link for the team: which topic to start with, and up to three questions. No names, times or order are kept.</p>
      </TaskCard>
      <TaskCard n={2} title="What the team said" aside={<Tag>Shown from 4 answers</Tag>}>
        <ul>
          <Row left={<QPill id="Q07" size="sm" />}>5 votes to start here</Row>
          <Row left={<QPill id="Q12" size="sm" rise />}>3 votes to start here</Row>
        </ul>
        <p className="voice mt-3">“Can we agree on one place to track suggestions?”</p>
        <p className="t-small mt-3 text-muted">The questions you choose go into the kit under “Questions from the team”.</p>
      </TaskCard>
    </>
  );
}

function Record() {
  return (
    <>
      <TaskCard n={1} title="Add the meeting">
        <p className="voice rounded-lg bg-soft p-3">Paste your notes or upload a .pdf or .txt file. Names on the team list become “Team member”.</p>
      </TaskCard>
      <TaskCard n={2} title="Check what the AI pulled out">
        <ul className="list-disc space-y-1 pl-5">
          <li>Key points from the notes</li>
          <li>The team’s words, quoted exactly</li>
          <li>Suggestions marked “AI suggestion”, for you to accept or remove</li>
        </ul>
      </TaskCard>
      <TaskCard n={3} title="Check the commitments" aside={<span className="t-small text-muted">First review: 30 days after the meeting</span>}>
        <ul className="space-y-2">
          <Commitment item="Q07" text="Keep one shared log of ideas" meta="An owner from your team · a due date" />
          <Commitment item="Q07" text="Reply to every idea within a week" meta="An owner from your team · a due date" />
        </ul>
      </TaskCard>
    </>
  );
}

function Track() {
  return (
    <>
      <TaskCard n={1} title="Keep statuses up to date" aside={<span className="t-small text-muted">1 of 2 done · review in 12 days</span>}>
        <ul className="space-y-2">
          <Commitment item="Q07" text="Keep one shared log of ideas" meta="An owner from your team · a due date" status="Done" />
          <Commitment item="Q07" text="Reply to every idea within a week" meta="An owner from your team · a due date" status="In progress" />
        </ul>
      </TaskCard>
      <TaskCard n={2} title="Reminders">
        <p>To owners 7 days and 1 day before a due date and when it is overdue; to you, a Monday summary. Previews only: nothing is sent.</p>
      </TaskCard>
    </>
  );
}

function Review() {
  return (
    <>
      <TaskCard n={1} title="Confirm the statuses with the team">
        <ul className="space-y-2">
          <Commitment item="Q07" text="Keep one shared log of ideas" meta="From step 6 · change only if the team disagrees" status="Done" />
        </ul>
      </TaskCard>
      <TaskCard n={2} title="Record the team’s answers">
        <ul>
          <Row left="Yes">Did we do what we said?</Row>
          <Row left="Partially">Did it make a difference?</Row>
        </ul>
      </TaskCard>
      <TaskCard n={3} title="What next?">
        <p>Keep going for another round, choose a new focus, or change the goal. This is how the cycle ends or continues.</p>
      </TaskCard>
    </>
  );
}

export const PREVIEW: Record<number, React.ReactNode> = { 2: <Plan />, 3: <Invite />, 4: <Input />, 5: <Record />, 6: <Track />, 7: <Review /> };
