"use client";

import { useAnalysis } from "@/hooks/useAnalysis";
import UploadForm from "@/components/UploadForm";
import ReportView from "@/components/ReportView";
import { Button } from "@/components/ui/button";

export default function AnalysisClient() {
  const { phase, report, error, elapsed, submit, reset } = useAnalysis();
  const isActive = phase === "submitting" || phase === "polling";

  return (
    <div className="space-y-12">
      {phase === "idle" && <UploadForm onSubmit={submit} disabled={false} />}

      {isActive && (
        <div className="space-y-6 rounded-xl border border-border bg-white/60 p-10 backdrop-blur-[2px]">
          <p className="font-mono text-xs uppercase tracking-[0.08em] text-muted-foreground">
            Analyzing — {elapsed}s elapsed
          </p>
          <div className="h-px w-full overflow-hidden bg-border">
            <div className="h-full w-1/3 animate-[indeterminate_1.6s_ease-in-out_infinite] bg-foreground" />
          </div>
          <p className="text-sm text-foreground/70">
            Six agents are reading your deck and transcript, searching the web, and writing the memo.
          </p>
          <style>{`
            @keyframes indeterminate {
              0% { transform: translateX(-100%); }
              100% { transform: translateX(400%); }
            }
          `}</style>
        </div>
      )}

      {phase === "error" && (
        <div className="space-y-4 rounded-xl border border-destructive/40 bg-white/60 p-8 backdrop-blur-[2px]">
          <p className="font-mono text-xs uppercase tracking-[0.08em] text-destructive">Analysis failed</p>
          <p className="text-sm text-foreground/80">{error}</p>
          <Button variant="outline" onClick={reset}>Try again</Button>
        </div>
      )}

      {phase === "done" && report && (
        <div className="space-y-8">
          <div className="flex justify-end">
            <Button variant="outline" size="sm" onClick={reset}>
              New analysis
            </Button>
          </div>
          <ReportView report={report} />
        </div>
      )}
    </div>
  );
}
