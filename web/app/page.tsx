import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import HeroDecoration from "@/components/site/HeroDecoration";

export default function Home() {
  return (
    <main className="relative h-screen overflow-hidden bg-background">
      <header className="absolute inset-x-0 top-0 z-40">
        <div className="mx-auto flex h-20 max-w-[1400px] items-center px-8">
          <Link href="/" className="flex items-baseline gap-1">
            <span className="text-xl font-medium tracking-tight">Truth</span>
            <span className="font-mono text-[10px] text-muted-foreground">™</span>
          </Link>
        </div>
      </header>

      <HeroDecoration />

      <section className="relative mx-auto flex h-full max-w-[1400px] flex-col justify-center px-8 pt-20">
        <p className="flex items-center gap-3 font-mono text-sm text-muted-foreground">
          <span className="inline-block h-px w-10 bg-muted-foreground/70" />
          The agentic ATS for venture diligence
        </p>
        <h1 className="mt-10 max-w-[15ch] text-[clamp(60px,11vw,200px)] font-normal leading-[0.95] tracking-[-0.025em]">
          The platform to <span className="text-neutral-400">find truth.</span>
        </h1>
        <div className="mt-12 flex flex-col gap-8 md:flex-row md:items-end md:justify-between">
          <p className="max-w-md text-lg leading-relaxed text-foreground/75">
            Upload a deck and a founder call/video. Our orchestration
            researches, evaluates, and writes a cited Bull/Bear memo in
            minutes. Every claim links back to a source.
          </p>
          <Button asChild size="lg">
            <Link href="/analyze">
              Start analyzing
              <ArrowRight />
            </Link>
          </Button>
        </div>
      </section>
    </main>
  );
}
