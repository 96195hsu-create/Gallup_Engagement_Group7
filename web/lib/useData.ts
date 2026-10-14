"use client";

import { useEffect, useState } from "react";
import { useTeam } from "./team";

/** Fetches team data; refetches when the team changes or after any action (version bump). */
export function useData<T>(fetcher: (teamId: string) => Promise<T>): T | null {
  const { teamId, version } = useTeam();
  const [data, setData] = useState<T | null>(null);
  useEffect(() => {
    let live = true;
    fetcher(teamId).then((d) => live && setData(d)).catch(() => live && setData(null));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [teamId, version]);
  return data;
}
