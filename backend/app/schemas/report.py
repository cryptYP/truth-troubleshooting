from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Source(BaseModel):
    source_id: str  # "deck:p4" | "transcript:t-00:12:30" | "url:https://..."
    title: str
    kind: Literal["deck", "transcript", "url"]


class Citation(BaseModel):
    source_id: str
    quote: str


class Insight(BaseModel):
    kind: Literal["contradiction", "hidden_relation", "value_prop", "value_degradation"]
    summary: str
    citations: list[Citation] = Field(min_length=1)


class MarketPlayer(BaseModel):
    name: str
    note: str
    citations: list[Citation] = Field(min_length=1)


class Market(BaseModel):
    niche: str
    key_players: list[MarketPlayer]
    citations: list[Citation] = Field(min_length=1)


class Risk(BaseModel):
    summary: str
    citations: list[Citation]

    @model_validator(mode="after")
    def citations_required_unless_insufficient(self) -> "Risk":
        if self.summary != "data insufficient" and not self.citations:
            raise ValueError("non-placeholder Risk must have >=1 citation")
        return self


class Report(BaseModel):
    company_name: str
    insights: list[Insight] = Field(min_length=1)
    market: Market
    risks: list[Risk] = Field(min_length=3)
    bull: list[str]
    bear: list[str]
    recommendation: Literal["Strong Pursue", "Pursue", "Pass"]
    sources: list[Source] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_source_references(self) -> "Report":
        valid_ids = {source.source_id for source in self.sources}

        missing = [
            citation.source_id
            for insight in self.insights
            for citation in insight.citations
            if citation.source_id not in valid_ids
        ]
        missing += [
            citation.source_id
            for player in self.market.key_players
            for citation in player.citations
            if citation.source_id not in valid_ids
        ]
        missing += [
            citation.source_id
            for citation in self.market.citations
            if citation.source_id not in valid_ids
        ]
        missing += [
            citation.source_id
            for risk in self.risks
            for citation in risk.citations
            if citation.source_id not in valid_ids
        ]

        if missing:
            raise ValueError(f"Citations reference source_ids not in sources: {missing}")

        for section_name, points in (("bull", self.bull), ("bear", self.bear)):
            for point in points:
                refs = re.findall(r"\[([^\[\]]+)\]", point)
                if not refs:
                    raise ValueError(
                        f"{section_name} entries must include at least one [source_id] reference"
                    )
                unknown = [ref for ref in refs if ref not in valid_ids]
                if unknown:
                    raise ValueError(
                        f"{section_name} entries reference unknown source_ids: {unknown}"
                    )
        return self
