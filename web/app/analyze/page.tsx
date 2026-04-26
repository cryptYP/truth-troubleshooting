import AnalysisClient from "@/components/AnalysisClient";
import Header from "@/components/site/Header";

export default function AnalyzePage() {
  return (
    <>
      <Header variant="solid" logoOnly />
      <main className="min-h-screen bg-background">
        <div className="mx-auto max-w-4xl px-8 py-20">
          <p className="eyebrow">— New analysis</p>
          <h1 className="mt-6 text-[clamp(40px,6vw,80px)] font-normal leading-[1] tracking-[-0.02em]">
            Drop the deck.<br />
            <span className="text-neutral-400">Get the truth.</span>
          </h1>
          <p className="mt-8 max-w-xl text-base leading-relaxed text-foreground/70">
            Upload a pitch deck (and optionally a founder-call transcript). Six
            Claude agents will write a cited Bull/Bear memo.
          </p>
          <div className="mt-16">
            <AnalysisClient />
          </div>
        </div>
      </main>
    </>
  );
}
