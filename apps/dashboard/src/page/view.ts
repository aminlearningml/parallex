import { useSyncExternalStore } from "react";

const VIEWS = ["engine", "models", "how", "ideas"] as const;
export type View = (typeof VIEWS)[number];

/** The view is in the address, so reload and the back button work, and you can keep a link to it. */
export function useView(): View {
  const part = useSyncExternalStore(
    (changed) => {
      window.addEventListener("hashchange", changed);
      return () => window.removeEventListener("hashchange", changed);
    },
    () => window.location.hash,
    () => "",
  );
  return VIEWS.find((view) => part === `#${view}`) ?? "engine";
}

export function show(view: View): void {
  window.location.hash = view;
}
