"use client";

/* Line icons for the parts of a step. One shape per kind of work, used the same way on every page. */
const ICON = {
  goal: <path d="M9 2.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM9 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM9 8.5v1" />,
  cards: <path d="M2.5 4h4v10h-4zM7 4h4v10H7zM11.5 4h4v10h-4z" />,
  list: <path d="M3 4.5h2M3 9h2M3 13.5h2M8 4.5h7M8 9h7M8 13.5h7" />,
  history: <path d="M3 9a6 6 0 1 0 1.8-4.3M3 3v3h3M9 5.5V9l2.5 1.5" />,
  calendar: <path d="M3 4.5h12v10H3zM3 8h12M6 2.5v3M12 2.5v3" />,
  mail: <path d="M2.5 4.5h13v9h-13zM2.5 5l6.5 5 6.5-5" />,
  people: <path d="M6.5 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM2 15c0-2.5 2-4.5 4.5-4.5S11 12.5 11 15M12 8a2 2 0 1 0 0-4M13 10.5c1.7.4 3 1.9 3 4" />,
  form: <path d="M4 2.5h10v13H4zM6.5 6h5M6.5 9h5M6.5 12h3" />,
  answers: <path d="M3 4h12v7H8l-3 3v-3H3z" />,
  bell: <path d="M5 12V8a4 4 0 0 1 8 0v4l1.5 1.5h-11zM7.5 15.5h3" />,
  evidence: <path d="M3 15V9M9 15V3M15 15v-4M2 15.5h14" />,
  summary: <path d="M5 2.5h6l3 3v10H5zM11 2.5v3h3M7.5 9h4M7.5 12h4" />,
  next: <path d="M3 9h11M10 4.5L14.5 9 10 13.5" />,
};
export type IconName = keyof typeof ICON;

export function Icon({ name, className = "" }: { name: IconName; className?: string }) {
  return (
    <svg aria-hidden width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      {ICON[name]}
    </svg>
  );
}

/** Where the last part of a map points: the action bar at the bottom. */
export function BarAnchor({ id }: { id: string }) {
  return <span id={id} aria-hidden className="block scroll-mt-24" />;
}
