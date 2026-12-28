import { useEffect, useRef, useState } from "react";

/**
 * Indeterminate top bar used for the initial route chunk.
 */
export function PageLoadingBar() {
  return (
    <div
      role="progressbar"
      aria-label="Loading page"
      aria-valuetext="Loading page"
      aria-valuemin={0}
      aria-valuemax={100}
      className="pointer-events-none fixed inset-x-0 top-0 z-[100] h-0.5 overflow-hidden bg-primary/15"
    >
      <div className="h-full w-1/3 bg-primary motion-safe:animate-[page-loading-progress_1.2s_ease-in-out_infinite] motion-reduce:w-full" />
    </div>
  );
}

/**
 * NProgress-style bar that appears during client-side route transitions,
 * trickles while the destination loads, and completes when it is ready.
 */
export function RouteProgressBar({ pending }: { pending: boolean }) {
  const [visible, setVisible] = useState(false);
  const [progress, setProgress] = useState(0);
  const progressRef = useRef(0);

  useEffect(() => {
    let showTimer: ReturnType<typeof setTimeout> | undefined;
    let finishTimer: ReturnType<typeof setTimeout> | undefined;
    let trickleTimer: ReturnType<typeof setInterval> | undefined;

    function updateProgress(next: number) {
      progressRef.current = next;
      setProgress(next);
    }

    function startTrickling() {
      setVisible(true);
      updateProgress(8);
      trickleTimer = setInterval(() => {
        const remaining = 90 - progressRef.current;
        updateProgress(
          Math.min(90, progressRef.current + Math.max(1, remaining * 0.08)),
        );
      }, 180);
    }

    if (pending) {
      showTimer = setTimeout(startTrickling, 120);
    } else if (progressRef.current > 0) {
      setVisible(true);
      updateProgress(100);
      finishTimer = setTimeout(() => {
        setVisible(false);
        updateProgress(0);
      }, 180);
    }

    return () => {
      if (showTimer) clearTimeout(showTimer);
      if (finishTimer) clearTimeout(finishTimer);
      if (trickleTimer) clearInterval(trickleTimer);
    };
  }, [pending]);

  if (!visible) return null;

  return (
    <div
      role="progressbar"
      aria-label="Loading page"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(progress)}
      aria-valuetext="Loading page"
      className="pointer-events-none fixed inset-x-0 top-0 z-[100] h-0.5"
    >
      <div
        className="h-full bg-primary shadow-sm transition-[width] duration-200 ease-out motion-reduce:transition-none"
        style={{ width: `${progress}%` }}
      />
    </div>
  );
}
