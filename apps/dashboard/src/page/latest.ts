import { useCallback, useEffect, useState } from "react";

/** Asks the server again and again. `lost`: it doesn't answer. */
export function useLatest<T>(address: string, every: number) {
  const [found, setFound] = useState<T | null>(null);
  const [lost, setLost] = useState(false);
  const look = useCallback(async () => {
    try {
      const answer = await fetch(address);
      if (!answer.ok) throw new Error(answer.statusText);
      setFound(await answer.json());
      setLost(false);
    } catch {
      setLost(true);
    }
  }, [address]);
  useEffect(() => {
    look();
    const timer = setInterval(look, every);
    return () => clearInterval(timer);
  }, [look, every]);
  return { found, lost, look };
}
