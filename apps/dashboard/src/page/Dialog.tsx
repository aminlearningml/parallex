import { type ReactNode, useEffect, useLayoutEffect, useRef } from "react";

type Shown = {
  title: string;
  above?: string;
  /** Buttons that show something else in the same window. They stay in sight. */
  steps?: ReactNode;
  close: () => void;
  children: ReactNode;
};

/** A window over the page. The browser's own <dialog> handles Escape and keeps the focus inside. */
export function Dialog({ title, above, steps, close, children }: Shown) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!box.current?.open) box.current?.showModal();
  }, []);
  // biome-ignore lint/correctness/useExhaustiveDependencies: something else is shown, so start at its top
  useLayoutEffect(() => {
    if (box.current) box.current.scrollTop = 0;
  }, [title, above]);
  const about = (
    <div aria-live="polite">
      <span className="small">{above}</span>
      <h2 id="dialog-title">{title}</h2>
    </div>
  );
  const shut = (
    <button type="button" className="plain" onClick={() => box.current?.close()}>
      Close
    </button>
  );
  return (
    // biome-ignore lint/a11y/useKeyWithClickEvents: with the keyboard, Escape closes it
    <dialog
      ref={box}
      aria-labelledby="dialog-title"
      onClose={close}
      onClick={(event) => event.target === box.current && box.current.close()}
    >
      {steps ? (
        <>
          <div className="steps-bar">
            {steps}
            {shut}
          </div>
          {about}
        </>
      ) : (
        <header>
          {about}
          {shut}
        </header>
      )}
      {children}
    </dialog>
  );
}
