"use client";

import { api } from "./api";
import { useData } from "./useData";

export type Role = "strength" | "opportunity";

/** This cycle's three items and their role, so every page colours them like step 1's cards
 *  (green strength, amber opportunity). Read-only; no model call. */
export function useItemRoles(): Record<string, Role> {
  const results = useData(api.results);
  return Object.fromEntries((results?.cards ?? []).map((c) => [c.item_id, c.role as Role]));
}
