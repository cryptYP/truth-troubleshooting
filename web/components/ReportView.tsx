import CitationBadge from "@/components/CitationBadge";
import type {
  Citation,
  InsightKind,
  Recommendation,
  Report,
  SourceKind,
} from "@/lib/types";

interface ReportViewProps {
  report: Report;
}

function recommendationPill(rec: Recommendation): string {
  if (rec === "Strong Pursue") return "bg-black text-white";
  if (rec === "Pursue") return "border border-foreground bg-transparent text-foreground";
  return "border border-foreground bg-transparent text-foreground line-through decoration-foreground";
}

const insightKindLabel: Record<InsightKind, string> = {
  contradiction: "Insight — Contradiction",
  hidden_relation: "Insight — Hidden relation",
  value_prop: "Insight — Value prop",
  value_degradation: "Insight — Value degradation",
};

const sourceKindLabel: Record<SourceKind, string> = {
  deck: "Deck",
  transcript: "Transcript",
  url: "URL",
};

function parseBullBearPoint(point: string): { text: string; sourceIds: string[] } {
  const sourceIds = Array.from(point.matchAll(/\[([^\[\]]+)\]/g), (match) => match[1]);
  const text = point.replace(/\s*\[[^\[\]]+\]/g, "").trim();
  return { text, sourceIds };
}

function CitationList({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {citations.map((c, i) => (
        <CitationBadge key={i} citation={c} />
      ))}
    </div>
  );
}

function Section({
  eyebrow,
  title,
  children,
}: {
  eyebrow: string;
  title?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-2xl border border-border bg-white/60 p-8 backdrop-blur-[2px]">
      <p className="eyebrow">{eyebrow}</p>
      {title && <h2 className="mt-3 text-2xl font-normal tracking-tight">{title}</h2>}
      <div className="mt-6">{children}</div>
    </section>
  );
}

function Stripe({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "positive" | "negative";
  children: React.ReactNode;
}) {
  const border =
    tone === "positive"
      ? "border-l-foreground"
      : tone === "negative"
        ? "border-l-muted-foreground"
        : "border-l-border";
  return (
    <li className={`border-l-2 pl-4 ${border}`}>{children}</li>
  );
}

export default function ReportView({ report }: ReportViewProps) {
  const sourcesByKind = (["deck", "transcript", "url"] as SourceKind[])
    .map((kind) => ({ kind, sources: report.sources.filter((s) => s.kind === kind) }))
    .filter((g) => g.sources.length > 0);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-6 border-b border-border pb-8">
        <div>
          <p className="eyebrow">— Investment memo</p>
          <h1 className="mt-3 text-[clamp(36px,5vw,64px)] font-normal leading-[1] tracking-[-0.02em]">
            {report.company_name}
          </h1>
        </div>
        <span
          className={`rounded-full px-5 py-2 text-sm font-medium ${recommendationPill(report.recommendation)}`}
        >
          {report.recommendation}
        </span>
      </div>

      {/* Insights */}
      {report.insights.length > 0 && (
        <Section eyebrow="— Insights">
          <ul className="space-y-5">
            {report.insights.map((insight, i) => (
              <Stripe key={i} tone="neutral">
                <p className="font-mono text-xs uppercase tracking-[0.08em] text-muted-foreground">
                  {insightKindLabel[insight.kind]}
                </p>
                <p className="mt-2 text-sm leading-relaxed">{insight.summary}</p>
                <CitationList citations={insight.citations} />
              </Stripe>
            ))}
          </ul>
        </Section>
      )}

      {/* Market */}
      <Section eyebrow="— Market" title={report.market.niche}>
        {report.market.key_players.length > 0 && (
          <div>
            <p className="font-mono text-xs uppercase tracking-[0.08em] text-muted-foreground">Key players</p>
            <ul className="mt-4 space-y-4">
              {report.market.key_players.map((player, i) => (
                <Stripe key={i}>
                  <p className="text-sm font-medium">{player.name}</p>
                  <p className="mt-1 text-sm text-foreground/70">{player.note}</p>
                  <CitationList citations={player.citations} />
                </Stripe>
              ))}
            </ul>
          </div>
        )}
        <CitationList citations={report.market.citations} />
      </Section>

      {/* Risks */}
      {report.risks.length > 0 && (
        <Section eyebrow="— Risks">
          <ul className="space-y-5">
            {report.risks.map((risk, i) =>
              risk.summary === "data insufficient" ? (
                <li
                  key={i}
                  className="font-mono text-xs uppercase tracking-[0.08em] text-muted-foreground"
                >
                  data insufficient
                </li>
              ) : (
                <Stripe key={i} tone="negative">
                  <p className="text-sm leading-relaxed">{risk.summary}</p>
                  <CitationList citations={risk.citations} />
                </Stripe>
              )
            )}
          </ul>
        </Section>
      )}

      {/* Bull / Bear side-by-side on wide screens */}
      <div className="grid gap-8 md:grid-cols-2">
        {report.bull.length > 0 && (
          <Section eyebrow="— Bull case">
            <ul className="space-y-5">
              {report.bull.map((point, i) => {
                const parsed = parseBullBearPoint(point);
                return (
                  <Stripe key={i} tone="positive">
                    <p className="text-sm leading-relaxed">{parsed.text}</p>
                    {parsed.sourceIds.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {parsed.sourceIds.map((sourceId, idx) => (
                          <code
                            key={`${sourceId}-${idx}`}
                            className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wide text-muted-foreground"
                          >
                            {sourceId}
                          </code>
                        ))}
                      </div>
                    )}
                  </Stripe>
                );
              })}
            </ul>
          </Section>
        )}

        {report.bear.length > 0 && (
          <Section eyebrow="— Bear case">
            <ul className="space-y-5">
              {report.bear.map((point, i) => {
                const parsed = parseBullBearPoint(point);
                return (
                  <Stripe key={i} tone="negative">
                    <p className="text-sm leading-relaxed">{parsed.text}</p>
                    {parsed.sourceIds.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {parsed.sourceIds.map((sourceId, idx) => (
                          <code
                            key={`${sourceId}-${idx}`}
                            className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wide text-muted-foreground"
                          >
                            {sourceId}
                          </code>
                        ))}
                      </div>
                    )}
                  </Stripe>
                );
              })}
            </ul>
          </Section>
        )}
      </div>

      {/* Sources */}
      {report.sources.length > 0 && (
        <Section eyebrow="— Sources">
          <div className="space-y-6">
            {sourcesByKind.map(({ kind, sources }) => (
              <div key={kind}>
                <p className="font-mono text-xs uppercase tracking-[0.08em] text-muted-foreground">
                  {sourceKindLabel[kind]}
                </p>
                <ul className="mt-3 space-y-2">
                  {sources.map((src) => (
                    <li key={src.source_id} className="flex gap-3 text-sm">
                      <code className="shrink-0 rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
                        {src.source_id}
                      </code>
                      <span className="text-foreground/80">{src.title}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}
