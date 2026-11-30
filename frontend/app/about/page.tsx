"use client";

import { Card, TextLink } from "@/components/ui";

/** About this app (UX review items 27, 29 and 30): who sees what, how it reaches the team, what the synthetic data can and
 *  cannot show, and how the effect of a cycle will be tracked. Static text; no data, no model call. */
export default function AboutPage() {
  return (
    <div className="mx-auto w-full max-w-[760px] space-y-5 pb-12">
      <h1 className="t-title">About EnvolAI</h1>
      <p className="">
        EnvolAI helps a manager turn the team&apos;s Q12 survey results into one team conversation, a few commitments the team
        owns, and check-ins until the next survey.
      </p>

      <Section title="Who sees what">
        <li>You see your own team only. You sign in, and the app shows no other team&apos;s page.</li>
        <li>Team members see only the anonymous form (Gather input) and the team check (Review and decide). No names, times or order are kept.</li>
        <li>Results are hidden when fewer than 4 people answered a survey. No one person&apos;s answers are ever shown.</li>
        <li>Nothing goes to HR or your own manager. You decide whether to share the cycle summary.</li>
      </Section>

      <Section title="What the AI does, and what it does not">
        <li>Code computes every score, change, rank and date. The AI only writes wording: the kit, the notes summary, ideas.</li>
        <li>You confirm everything the AI writes before it is saved. Names are replaced with &ldquo;Team member&rdquo; before any text reaches the AI.</li>
        <li>The AI never guesses why a score changed. It asks questions for the team to answer.</li>
      </Section>

      <Section title="How it reaches your team">
        <li>Invitations and reminders open in your own email app, ready to send, and the meeting downloads for your calendar. The app never sends anything by itself and reads no calendar.</li>
        <li>The calendar files (.ics) and the messages for Teams or Slack are real. Your team answers the form and the team check by their links.</li>
        <li>The &ldquo;Add sample answers&rdquo; buttons fill in made-up answers so you can try steps 4 and 7 without a team.</li>
      </Section>

      <Section title="Limits of the data">
        <li>All teams, people and results are synthetic: made for a course, not from a real company.</li>
        <li>
          &ldquo;Compared with other teams in this company&rdquo; (the Synthetic Benchmark) compares your team with the other synthetic teams. It is
          not Gallup&apos;s benchmark.
        </li>
        <li>A change between two surveys can be noise in a small team. The app shows the change, not its cause.</li>
        <li>Business goals sit beside the Q12 items. The survey does not show that one causes the other.</li>
      </Section>

      <Section title="Did it help? How the effect is tracked">
        <li>Each cycle stores its items to improve and its commitments with their final status.</li>
        <li>
          When the next survey arrives, Decision history shows those items&apos; scores before and after, beside what the team did.
          This is a before-and-after view, not proof of cause.
        </li>
        <li>Across teams, the same record would let the organization compare items worked on with items not worked on.</li>
      </Section>

      <p>
        <TextLink href="/">Back to home</TextLink>
      </p>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card className="p-5">
      <h2 className="t-section">{title}</h2>
      <ul className="mt-2 list-disc space-y-1.5 pl-5">{children}</ul>
    </Card>
  );
}
