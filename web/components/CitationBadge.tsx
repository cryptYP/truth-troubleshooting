"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";

interface CitationBadgeProps {
  citation: { source_id: string; quote: string };
}

export default function CitationBadge({ citation }: CitationBadgeProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <span className="inline-flex flex-wrap items-start gap-1">
      <Badge
        variant="outline"
        className="cursor-pointer select-none text-[10px] uppercase tracking-wide hover:bg-black/5"
        onClick={() => setExpanded((prev) => !prev)}
        role="button"
        aria-expanded={expanded}
      >
        {citation.source_id}
      </Badge>
      {expanded && (
        <span className="flex items-start gap-1 rounded-md border border-border bg-white/70 px-2 py-1 text-xs text-muted-foreground">
          <span className="flex-1 italic">&ldquo;{citation.quote}&rdquo;</span>
          <button
            onClick={() => setExpanded(false)}
            className="ml-1 shrink-0 font-semibold text-foreground hover:text-destructive"
            aria-label="Collapse citation"
          >
            ✕
          </button>
        </span>
      )}
    </span>
  );
}
