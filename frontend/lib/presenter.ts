"use client";

import { useEffect, useState } from "react";
import { api } from "./api";

/** Whether the demo presenter is signed in. Only the presenter sees "Add sample answers": made-up answers stand in
 *  for a team during a demo and are never offered to a manager (the back end checks it too). */
export function usePresenter(): boolean {
  const [presenter, setPresenter] = useState(false);
  useEffect(() => {
    api
      .me()
      .then((me) => setPresenter(!me.login_required || me.account?.account_id === "demo"))
      .catch(() => setPresenter(false));
  }, []);
  return presenter;
}
