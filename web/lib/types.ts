export type SourceKind = "deck" | "transcript" | "url";

export interface Source {
  source_id: string;
  title: string;
  kind: SourceKind;
}

export interface Citation {
  source_id: string;
  quote: string;
}

export type InsightKind =
  | "contradiction"
  | "hidden_relation"
  | "value_prop"
  | "value_degradation";

export interface Insight {
  kind: InsightKind;
  summary: string;
  citations: Citation[];
}

export interface MarketPlayer {
  name: string;
  note: string;
  citations: Citation[];
}

export interface Market {
  niche: string;
  key_players: MarketPlayer[];
  citations: Citation[];
}

export interface Risk {
  summary: string;
  citations: Citation[];
}

export type Recommendation = "Strong Pursue" | "Pursue" | "Pass";
export type BullBearPoint = string;

export interface Report {
  company_name: string;
  insights: Insight[];
  market: Market;
  risks: Risk[];
  bull: BullBearPoint[];
  bear: BullBearPoint[];
  recommendation: Recommendation;
  sources: Source[];
}

export type JobStatus = "running" | "done" | "error";

export interface JobRunning {
  status: "running";
}

export interface JobDone {
  status: "done";
  report: Report;
}

export interface JobError {
  status: "error";
  message: string;
}

export type JobResponse = JobRunning | JobDone | JobError;
