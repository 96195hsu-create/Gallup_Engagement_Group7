import type { CardRow } from "@/lib/api";
import { LEVEL_NAME } from "@/lib/format";
import { Card, ChangeChip, QPill } from "./ui";

/** "Linked Q12 items" strip under the page title (ui_reference A). Before the meeting it lists the
 *  three picked items and says the team picks one in the meeting. */
export function LinkedItems({ cards, note = "The team picks one in the meeting." }: { cards: CardRow[]; note?: string }) {
  if (!cards.length) return null;
  return (
    <Card className="flex flex-wrap items-center gap-x-5 gap-y-2 px-5 py-3.5">
      <span className="t-small text-muted">Linked Q12 items for this meeting</span>
      {cards.map((c) => (
        <span key={c.item_id} className="flex items-center gap-2">
          <QPill id={c.item_id} decline={c.decline} />
          <span>{c.label}</span>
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
