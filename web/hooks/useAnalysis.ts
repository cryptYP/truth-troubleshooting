"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { pollReport, submitAnalysis } from "@/lib/api";
import type { JobDone } from "@/lib/types";

type Phase = "idle" | "submitting" | "polling" | "done" | "error";

interface State {
  phase: Phase;
  jobId: string | null;
  report: JobDone["report"] | null;
  error: string | null;
  elapsed: number;
}

export function useAnalysis() {
  const [state, setState] = useState<State>({
    phase: "idle",
    jobId: null,
    report: null,
    error: null,
    elapsed: 0,
  });

  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startRef = useRef<number>(0);

  const clearPoller = useCallback(() => {
    if (intervalRef.current !== null) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const startPolling = useCallback(
    (jobId: string) => {
      startRef.current = Date.now();

      intervalRef.current = setInterval(async () => {
        setState((prev) => ({
          ...prev,
          elapsed: Math.floor((Date.now() - startRef.current) / 1000),
        }));

        try {
          const result = await pollReport(jobId);

          if (result.status === "done") {
            clearPoller();
            setState((prev) => ({
              ...prev,
              phase: "done",
              report: result.report,
            }));
          } else if (result.status === "error") {
            clearPoller();
            const msg = typeof result.message === "string"
              ? result.message
              : JSON.stringify(result.message);
            setState((prev) => ({
              ...prev,
              phase: "error",
              error: msg,
            }));
          }
        } catch (err) {
          clearPoller();
          setState((prev) => ({
            ...prev,
            phase: "error",
            error: err instanceof Error ? err.message : "Unknown error",
          }));
        }
      }, 2000);
    },
    [clearPoller]
  );

  const submit = useCallback(
    async (formData: FormData) => {
      setState({ phase: "submitting", jobId: null, report: null, error: null, elapsed: 0 });
      try {
        const jobId = await submitAnalysis(formData);
        setState((prev) => ({ ...prev, phase: "polling", jobId }));
        startPolling(jobId);
      } catch (err) {
        setState((prev) => ({
          ...prev,
          phase: "error",
          error: err instanceof Error ? err.message : "Submission failed",
        }));
      }
    },
    [startPolling]
  );

  const reset = useCallback(() => {
    clearPoller();
    setState({ phase: "idle", jobId: null, report: null, error: null, elapsed: 0 });
  }, [clearPoller]);

  useEffect(() => () => clearPoller(), [clearPoller]);

  return { ...state, submit, reset };
}
