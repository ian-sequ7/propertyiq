"""
Tests for PropertyIQ scoring algorithm.
"""

import pytest
from api.scoring import PropertyScorer


@pytest.fixture
def scorer():
    return PropertyScorer()


class TestPropertyScorer:
    """Test suite for PropertyScorer."""

    def test_calculate_preview_score_low_data(self, scorer):
        """Test preview score with minimal data."""
        preview_data = {
            "permits_count": 0,
            "crimes_count": 0,
            "businesses_count": 0
        }

        result = scorer.calculate_preview_score(preview_data)

        assert "range_midpoint" in result
        assert "category" in result
        assert "top_factors" in result
        assert 0 <= result["range_midpoint"] <= 100

    def test_calculate_preview_score_high_activity(self, scorer):
        """Test preview score with high activity."""
        preview_data = {
            "permits_count": 20,
            "crimes_count": 2,
            "businesses_count": 15
        }

        result = scorer.calculate_preview_score(preview_data)

        # High permits + low crime + high business should score well
        assert result["range_midpoint"] >= 50
        assert result["category"] in ["Excellent", "Good", "Fair"]

    def test_analyze_empty_data(self, scorer):
        """Test full analysis with no data."""
        property_data = {
            "permits": [],
            "crimes": [],
            "businesses": [],
            "demographics": {},
            "amenities": []
        }

        result = scorer.analyze(property_data)

        assert "total_score" in result
        assert "recommendation" in result
        assert "top_factors" in result
        assert 0 <= result["total_score"] <= 100

    def test_analyze_high_crime(self, scorer):
        """Test that high crime area scores poorly on safety."""
        property_data = {
            "permits": [],
            "crimes": [
                {"category": "ASSAULT", "description": "Battery", "date": "2024-01-01"},
                {"category": "ROBBERY", "description": "Armed robbery", "date": "2024-01-02"},
                {"category": "BURGLARY", "description": "Breaking and entering", "date": "2024-01-03"},
            ] * 5,  # 15 serious crimes
            "businesses": [],
            "demographics": {},
            "amenities": []
        }

        result = scorer.analyze(property_data)

        # High crime should result in lower safety score
        assert result["safety"]["score"] < 50
        assert any("crime" in f["description"].lower() for f in result["safety"]["factors"])

    def test_analyze_high_construction(self, scorer):
        """Test that high construction activity scores well."""
        property_data = {
            "permits": [
                {"permit_number": f"P{i}", "description": "new construction", "estimated_cost": 500000, "months_ago": 3}
                for i in range(5)
            ],
            "crimes": [],
            "businesses": [],
            "demographics": {},
            "amenities": []
        }

        result = scorer.analyze(property_data)

        # High construction should boost infrastructure
        assert result["infrastructure"]["score"] >= 60

    def test_category_mapping(self, scorer):
        """Test score to category mapping."""
        assert scorer._get_category(85) == "Excellent"
        assert scorer._get_category(70) == "Good"
        assert scorer._get_category(55) == "Fair"
        assert scorer._get_category(40) == "Below Average"
        assert scorer._get_category(20) == "Poor"

    def test_recommendation_mapping(self, scorer):
        """Test score to recommendation mapping."""
        from api.scoring import ScoreResult

        infra = ScoreResult(score=80, factors=[], confidence="high")
        safety = ScoreResult(score=70, factors=[], confidence="high")
        econ = ScoreResult(score=60, factors=[], confidence="medium")

        assert scorer._get_recommendation(85, infra, safety, econ) == "Strong Buy"
        assert scorer._get_recommendation(70, infra, safety, econ) == "Buy"
        assert scorer._get_recommendation(55, infra, safety, econ) == "Hold"
