"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ArrowRight, FileText, FileType2 } from "lucide-react";

interface UploadFormProps {
  onSubmit: (formData: FormData) => void;
  disabled: boolean;
}

export default function UploadForm({ onSubmit, disabled }: UploadFormProps) {
  const deckRef = useRef<HTMLInputElement>(null);
  const transcriptRef = useRef<HTMLInputElement>(null);
  const [urls, setUrls] = useState<string>("");
  const [deckName, setDeckName] = useState<string | null>(null);
  const [transcriptName, setTranscriptName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const deck = deckRef.current?.files?.[0] ?? null;
    const transcript = transcriptRef.current?.files?.[0] ?? null;
    if (!deck) return setError("Please select a pitch deck PDF.");
    setError(null);

    const formData = new FormData();
    formData.append("deck", deck);
    if (transcript) formData.append("transcript", transcript);
    urls
      .split("\n")
      .map((url) => url.trim())
      .filter((url) => url.length > 0)
      .forEach((url) => formData.append("urls", url));
    onSubmit(formData);
  }

  return (
    <form className="space-y-10" onSubmit={handleSubmit}>
      <div className="grid gap-6 md:grid-cols-2">
        <Dropzone
          inputId="deck"
          label="01 — Pitch deck"
          hint="PDF · drag or click to upload"
          icon={<FileText className="h-5 w-5" />}
          accept=".pdf"
          inputRef={deckRef}
          fileName={deckName}
          onFile={(f) => setDeckName(f?.name ?? null)}
          disabled={disabled}
        />
        <Dropzone
          inputId="transcript"
          label="02 — Founder call (optional)"
          hint=".txt, .md, .vtt"
          icon={<FileType2 className="h-5 w-5" />}
          accept=".txt,.md,.vtt"
          inputRef={transcriptRef}
          fileName={transcriptName}
          onFile={(f) => setTranscriptName(f?.name ?? null)}
          disabled={disabled}
        />
      </div>

      <div>
        <label htmlFor="urls" className="eyebrow block">
          03 — URLs <span className="ml-2 normal-case tracking-normal text-muted-foreground/70">(optional, one per line)</span>
        </label>
        <textarea
          id="urls"
          rows={3}
          value={urls}
          onChange={(e) => setUrls(e.target.value)}
          disabled={disabled}
          className="mt-3 block w-full rounded-xl border border-border bg-white/60 px-4 py-3 text-sm placeholder:text-muted-foreground/60 focus:border-foreground focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
          placeholder="https://acme.com"
        />
      </div>

      {error !== null && (
        <p className="font-mono text-xs uppercase tracking-[0.08em] text-destructive">{error}</p>
      )}

      <div className="flex items-center gap-4 border-t border-border pt-8">
        <Button type="submit" size="lg" disabled={disabled}>
          {disabled ? "Analyzing…" : "Run analysis"}
          {!disabled && <ArrowRight />}
        </Button>
        <p className="font-mono text-xs text-muted-foreground">
          ≈ 60–90 seconds · 6 agents in parallel
        </p>
      </div>
    </form>
  );
}

interface DropzoneProps {
  inputId: string;
  label: string;
  hint: string;
  icon: React.ReactNode;
  accept: string;
  inputRef: React.RefObject<HTMLInputElement | null>;
  fileName: string | null;
  onFile: (f: File | null) => void;
  disabled: boolean;
}

function Dropzone({
  inputId,
  label,
  hint,
  icon,
  accept,
  inputRef,
  fileName,
  onFile,
  disabled,
}: DropzoneProps) {
  return (
    <label
      htmlFor={inputId}
      className="group flex cursor-pointer flex-col gap-3 rounded-xl border border-dashed border-foreground/25 bg-white/40 p-6 transition-colors hover:border-foreground hover:bg-white/70"
    >
      <span className="eyebrow">{label}</span>
      <div className="flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-full border border-border bg-background">
          {icon}
        </span>
        <span className="flex-1 truncate text-sm">
          {fileName ?? <span className="text-muted-foreground">{hint}</span>}
        </span>
      </div>
      <input
        id={inputId}
        ref={inputRef}
        type="file"
        accept={accept}
        disabled={disabled}
        onChange={(e) => onFile(e.target.files?.[0] ?? null)}
        className="hidden"
      />
    </label>
  );
}
