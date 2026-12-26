import { type ReactNode, useEffect, useRef } from "react";

type Shown = { title: string; above?: string; close: () => void; children: ReactNode };

/** A window over the page. The browser's own <dialog> handles Escape and keeps the focus inside. */
export function Dialog({ title, above, close, children }: Shown) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!box.current?.open) box.current?.showModal();
  }, []);
  return (
    // biome-ignore lint/a11y/useKeyWithClickEvents: with the keyboard, Escape closes it
    <dialog
      ref={box}
      aria-labelledby="dialog-title"
      onClose={close}
      onClick={(event) => event.target === box.current && box.current.close()}
    >
      <header>
        <div>
          <span className="small">{above}</span>
          <h2 id="dialog-title">{title}</h2>
        </div>
        <button type="button" className="plain" onClick={() => box.current?.close()}>
          Close
        </button>
      </header>
      {children}
    </dialog>
  );
}
