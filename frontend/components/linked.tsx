import type { CardRow } from "@/lib/api";
import { LEVEL_NAME } from "@/lib/format";
import { Card, ChangeChip, QPill } from "./ui";

/** "Linked Q12 items" strip under the page title (ui_reference A). Before the meeting it lists the
 *  three picked items and says the team picks one in the meeting. */
/** "This cycle's items" (SPEC v1.7 0.1): the three ranked items. Focus items (0–3, chosen in the meeting) are marked
 *  only after the meeting record is confirmed. */
export function LinkedItems({ cards, focus = [], note = "The team chooses its focus items in the meeting." }: { cards: CardRow[]; focus?: string[]; note?: string }) {
  if (!cards.length) return null;
  return (
    <Card className="flex flex-wrap items-center gap-x-5 gap-y-2 px-5 py-3.5">
      <span className="t-small text-muted">This cycle’s items</span>
      {cards.map((c) => (
        <span key={c.item_id} className="flex items-center gap-2">
          <QPill id={c.item_id} decline={c.decline} />
          <span>{c.label}</span>
          {focus.includes(c.item_id) && <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Focus</span>}
        </span>
      ))}
      <span className="t-small ml-auto text-muted">{note}</span>
    </Card>
  );
}

/** One linked item with its verbatim statement and one line of context (Review, Track). */
export function LinkedItem({ card }: { card: CardRow }) {
  return (
    <Card className={`flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 ${card.decline ? "border-l-4 border-l-flag-bar" : ""}`}>
      <div>
        <p className="t-small text-muted">Linked Q12 item</p>
        <QPill id={card.item_id} decline={card.decline} />
      </div>
      <p className="voice min-w-[240px] flex-1 text-[1.0625rem]">{card.text}</p>
      <div className="t-small text-right">
        <p>{card.level ? LEVEL_NAME[card.level] : "Overall"}</p>
        <p className="flex items-center gap-2">
          {card.mean} now <ChangeChip change={card.change} decline={card.decline} />
        </p>
      </div>
    </Card>
  );
}
