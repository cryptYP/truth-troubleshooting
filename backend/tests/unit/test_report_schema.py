from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.report import Insight, Report, Risk

_FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


def test_sample_report_loads() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    report = Report.model_validate(raw)
    assert report.company_name == "Synthara"


def test_risk_without_citation_raises() -> None:
    with pytest.raises(ValidationError):
        Risk(summary="Some real risk finding", citations=[])


def test_report_with_two_risks_raises() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["risks"] = raw["risks"][:2]
    with pytest.raises(ValidationError):
        Report.model_validate(raw)


def test_report_with_zero_insights_raises() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["insights"] = []
    with pytest.raises(ValidationError):
        Report.model_validate(raw)


def test_insight_requires_at_least_one_citation() -> None:
    with pytest.raises(ValidationError):
        Insight(kind="value_prop", summary="Automates close workflows", citations=[])


def test_data_insufficient_risk_allows_empty_citations() -> None:
    risk = Risk(summary="data insufficient", citations=[])
    assert risk.summary == "data insufficient"


def test_bull_bear_must_be_string_points() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["bull"] = [{"text": "legacy shape", "citations": [{"source_id": "deck:p3", "quote": "x"}]}]
    with pytest.raises(ValidationError):
        Report.model_validate(raw)


def test_bull_point_requires_source_reference() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["bull"] = ["No source reference here"]
    with pytest.raises(ValidationError):
        Report.model_validate(raw)


def test_bull_point_rejects_unknown_source_reference() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["bull"] = ["Strong PMF signal. [deck:p999]"]
    with pytest.raises(ValidationError):
        Report.model_validate(raw)


def test_bear_point_requires_source_reference() -> None:
    raw = json.loads((_FIXTURES / "sample_report.json").read_text())
    raw["bear"] = ["No source reference here either"]
    with pytest.raises(ValidationError):
        Report.model_validate(raw)
