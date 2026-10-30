import Image from "next/image";

const MARK = { width: 392, height: 145 }; // public/envolai-mark.png

/** The product's mark and name, in the app's own type. `tagline` adds the promise under the name. */
export function Brand({ size = "sm", tagline = false }: { size?: "sm" | "lg"; tagline?: boolean }) {
  const height = size === "lg" ? 44 : 24;
  return (
    <span className="inline-flex items-center gap-2.5">
      <Image src="/envolai-mark.png" alt="" width={Math.round((height * MARK.width) / MARK.height)} height={height} priority />
      <span className="leading-tight">
        <span className={`block font-bold tracking-tight text-ink ${size === "lg" ? "text-[1.625rem]" : "text-[1.125rem]"}`}>EnvolAI</span>
        {tagline && <span className="t-small block text-muted">Turn insights into meaningful action</span>}
      </span>
    </span>
  );
}
