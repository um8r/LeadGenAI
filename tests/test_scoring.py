from backend.schemas import ResearchAgentOutput
from backend.services.lead_scorer import (
    classify,
    compute_score_breakdown,
    score_business_need,
    score_company_size,
    score_decision_maker,
    score_industry,
    score_location,
    score_tech_signals,
    qualify_lead,
)


def test_classify_thresholds():
    assert classify(95) == "Hot"
    assert classify(90) == "Hot"
    assert classify(89) == "Qualified"
    assert classify(75) == "Qualified"
    assert classify(74) == "Potential"
    assert classify(50) == "Potential"
    assert classify(49) == "Low Priority"
    assert classify(0) == "Low Priority"


def test_score_industry_exact_match_scores_max():
    assert score_industry("Restaurants", "Restaurants") == 25


def test_score_industry_no_match_scores_low():
    assert score_industry("Manufacturing", "Restaurants") == 5


def test_score_industry_no_target_is_neutral():
    assert score_industry("Anything", "") == 15


def test_score_location_match():
    assert score_location("Austin, TX", "Austin, TX") == 15
    assert score_location("Somewhere Else", "Austin, TX") in (2, 8)


def test_score_company_size_within_range():
    assert score_company_size("11-50", 1, 200) == 15


def test_score_company_size_out_of_range():
    assert score_company_size("51-200", 1, 10) == 2


def test_score_business_need_scales_with_pain_points():
    assert score_business_need([]) == 5
    assert score_business_need(["a"]) == 12
    assert score_business_need(["a", "b", "c", "d"]) == 20  # capped at 20


def test_score_tech_signals_capped_at_10():
    assert score_tech_signals(["a", "b", "c", "d", "e", "f"], []) == 10


def test_score_decision_maker_role_match():
    assert score_decision_maker("Owner", "Owner") == 15
    assert score_decision_maker("Unknown", "Owner") == 3


def test_breakdown_totals_never_exceed_100():
    research = ResearchAgentOutput(
        industry="Restaurants",
        possible_pain_points=["a", "b", "c", "d", "e"],
        technologies=["a", "b", "c", "d", "e"],
        business_signals=["a", "b"],
    )
    company = {"location": "Austin, TX", "company_size": "11-50", "contact_role": "Owner"}
    campaign = {
        "target_industry": "Restaurants", "target_location": "Austin, TX",
        "min_company_size": 1, "max_company_size": 200, "target_role": "Owner",
    }
    breakdown = compute_score_breakdown(company, research, campaign)
    assert breakdown["total"] <= 100


def test_qualify_lead_uses_deterministic_score_without_claude(monkeypatch):
    from backend.services import lead_scorer
    monkeypatch.setattr(lead_scorer.claude_service, "is_configured", False)

    research = ResearchAgentOutput(industry="Restaurants", possible_pain_points=["slow ordering"])
    company = {"location": "Austin, TX", "company_size": "11-50", "contact_role": "Owner"}
    campaign = {
        "target_industry": "Restaurants", "target_location": "Austin, TX",
        "min_company_size": 1, "max_company_size": 200, "target_role": "Owner",
    }
    result = qualify_lead(company, campaign, research)
    expected_breakdown = compute_score_breakdown(company, research, campaign)
    assert result.score == expected_breakdown["total"]
    assert result.classification == classify(expected_breakdown["total"])
