import { useSyncExternalStore } from "react";

export type View = "engine" | "models";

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
  return part === "#models" ? "models" : "engine";
}

export function show(view: View): void {
  window.location.hash = view;
}
