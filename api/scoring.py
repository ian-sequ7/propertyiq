"""
PropertyIQ Scoring Algorithm

Calculates property investment scores based on:
- Infrastructure (40%): Building permits, construction activity, transit/amenities
- Safety (35%): Crime trends, incident types, resolution rates
- Economic (25%): Business activity, income levels, growth indicators
"""

from dataclasses import dataclass
from typing import Optional
from api.config import settings


@dataclass
class ScoreResult:
    """Individual component score result."""
    score: int  # 0-100
    factors: list[dict]
    confidence: str


class PropertyScorer:
    """
    Main scoring engine for PropertyIQ.

    Uses weighted algorithm (no ML initially) to calculate investment scores.
    Designed for easy calibration and future ML integration.
    """

    def __init__(self):
        self.weights = {
            "infrastructure": settings.weight_infrastructure,
            "safety": settings.weight_safety,
            "economic": settings.weight_economic
        }

        # Crime severity weights
        self.crime_weights = {
            "HOMICIDE": 15,
            "RAPE": 12,
            "ROBBERY": 10,
            "ASSAULT": 10,
            "BURGLARY": 6,
            "LARCENY/THEFT": 4,
            "MOTOR VEHICLE THEFT": 5,
            "ARSON": 8,
            "VANDALISM": 2,
            "DRUG/NARCOTIC": 3,
            "DISORDERLY CONDUCT": 1,
            "OTHER": 1
        }

        # Permit value weights
        self.permit_weights = {
            "new_construction": 10,
            "addition": 6,
            "renovation": 4,
            "repair": 2,
            "demolition": -2
        }

    def analyze(self, property_data: dict) -> dict:
        """
        Perform full property analysis.

        Args:
            property_data: Collected data from all sources

        Returns:
            Complete analysis with scores, factors, and recommendations
        """
        # Calculate component scores
        infrastructure = self._score_infrastructure(property_data.get("permits", []),
                                                     property_data.get("amenities", []))
        safety = self._score_safety(property_data.get("crimes", []))
        economic = self._score_economic(property_data.get("businesses", []),
                                         property_data.get("demographics", {}))

        # Calculate weighted total
        total_score = int(
            infrastructure.score * self.weights["infrastructure"] +
            safety.score * self.weights["safety"] +
            economic.score * self.weights["economic"]
        )
        total_score = max(0, min(100, total_score))

        # Determine category and recommendation
        category = self._get_category(total_score)
        recommendation = self._get_recommendation(total_score, infrastructure, safety, economic)

        # Aggregate top factors
        all_factors = (
            infrastructure.factors +
            safety.factors +
            economic.factors
        )
        top_factors = sorted(all_factors, key=lambda x: abs(x["impact"]), reverse=True)[:3]

        # Identify risks and opportunities
        risk_factors = [f["description"] for f in all_factors if f["impact"] < 0][:3]
        opportunities = [f["description"] for f in all_factors if f["impact"] > 5][:3]

        # Determine confidence level
        confidence = self._calculate_confidence(property_data)

        return {
            "total_score": total_score,
            "category": category,
            "recommendation": recommendation,
            "infrastructure": {"score": infrastructure.score, "factors": infrastructure.factors},
            "safety": {"score": safety.score, "factors": safety.factors},
            "economic": {"score": economic.score, "factors": economic.factors},
            "top_factors": top_factors,
            "risk_factors": risk_factors,
            "opportunities": opportunities,
            "confidence": confidence,
            "highlights": self._get_highlights(property_data)
        }

    def calculate_preview_score(self, preview_data: dict) -> dict:
        """
        Calculate quick preview score for free tier.
        Uses simplified scoring for speed.
        """
        # Quick estimates
        permits_count = preview_data.get("permits_count", 0)
        crimes_count = preview_data.get("crimes_count", 0)
        businesses_count = preview_data.get("businesses_count", 0)

        # Rough scoring
        infra_estimate = min(permits_count * 3, 40)
        safety_estimate = max(35 - (crimes_count * 2), 0)
        econ_estimate = min(businesses_count * 2, 25)

        rough_score = int(infra_estimate + safety_estimate + econ_estimate)
        rough_score = max(0, min(100, rough_score))

        # Add variance for range display
        range_low = max(0, rough_score - 10)
        range_high = min(100, rough_score + 10)

        category = self._get_category(rough_score)

        # Generate teaser factors
        factors = []
        if permits_count > 5:
            factors.append("High construction activity nearby")
        elif permits_count > 0:
            factors.append("Some development in area")

        if crimes_count < 5:
            factors.append("Low crime neighborhood")
        elif crimes_count > 20:
            factors.append("Elevated crime - review recommended")

        if businesses_count > 10:
            factors.append("Thriving business district")

        if not factors:
            factors = ["Standard neighborhood metrics", "Full report reveals insights"]

        return {
            "range_midpoint": rough_score,
            "range_low": range_low,
            "range_high": range_high,
            "category": category,
            "top_factors": factors[:2]
        }

    def _score_infrastructure(self, permits: list, amenities: list) -> ScoreResult:
        """Score infrastructure based on permits and nearby amenities."""
        factors = []
        score = 50  # Baseline

        if not permits:
            factors.append({
                "category": "infrastructure",
                "description": "Limited construction activity nearby",
                "impact": -5
            })
            score -= 5
        else:
            # Count high-value permits
            high_value = sum(1 for p in permits if p.get("estimated_cost", 0) > 100000)
            recent = sum(1 for p in permits if p.get("months_ago", 12) < 6)

            if high_value > 3:
                factors.append({
                    "category": "infrastructure",
                    "description": f"{high_value} major construction projects within 0.5 miles",
                    "impact": 15
                })
                score += 15
            elif high_value > 0:
                factors.append({
                    "category": "infrastructure",
                    "description": f"{high_value} significant construction project(s) nearby",
                    "impact": 8
                })
                score += 8

            if recent > 5:
                factors.append({
                    "category": "infrastructure",
                    "description": "Active development momentum (recent permits)",
                    "impact": 10
                })
                score += 10

        # Amenities scoring
        if amenities:
            transit_nearby = any(a.get("type") == "transit" for a in amenities)
            restaurants = sum(1 for a in amenities if a.get("type") == "restaurant")

            if transit_nearby:
                factors.append({
                    "category": "infrastructure",
                    "description": "Excellent public transit access",
                    "impact": 8
                })
                score += 8

            if restaurants > 10:
                factors.append({
                    "category": "infrastructure",
                    "description": "Vibrant dining/entertainment scene",
                    "impact": 5
                })
                score += 5

        return ScoreResult(
            score=max(0, min(100, score)),
            factors=factors,
            confidence="high" if permits else "medium"
        )

    def _score_safety(self, crimes: list) -> ScoreResult:
        """Score safety based on crime data and trends."""
        factors = []
        score = 70  # Baseline - assume decent unless proven otherwise

        if not crimes:
            factors.append({
                "category": "safety",
                "description": "No recent crime incidents in immediate area",
                "impact": 15
            })
            return ScoreResult(score=85, factors=factors, confidence="medium")

        # Calculate weighted crime score
        total_weight = 0
        violent_count = 0
        property_count = 0

        for crime in crimes:
            category = crime.get("category", "OTHER").upper()
            weight = self.crime_weights.get(category, 1)
            total_weight += weight

            if category in ["HOMICIDE", "RAPE", "ROBBERY", "ASSAULT"]:
                violent_count += 1
            elif category in ["BURGLARY", "LARCENY/THEFT", "MOTOR VEHICLE THEFT"]:
                property_count += 1

        # Adjust score based on crime weight
        if total_weight > 50:
            score -= 30
            factors.append({
                "category": "safety",
                "description": "Elevated crime levels - careful evaluation recommended",
                "impact": -20
            })
        elif total_weight > 20:
            score -= 15
            factors.append({
                "category": "safety",
                "description": "Moderate crime activity in area",
                "impact": -10
            })
        elif total_weight < 10:
            score += 10
            factors.append({
                "category": "safety",
                "description": "Low crime area - safer than SF average",
                "impact": 10
            })

        # Violent crime is a major red flag
        if violent_count > 2:
            factors.append({
                "category": "safety",
                "description": f"{violent_count} violent incidents in past 6 months - significant concern",
                "impact": -15
            })
            score -= 15

        # TODO: Add trend analysis (improving vs declining)

        return ScoreResult(
            score=max(0, min(100, score)),
            factors=factors,
            confidence="high"
        )

    def _score_economic(self, businesses: list, demographics: dict) -> ScoreResult:
        """Score economic vitality based on business activity and demographics."""
        factors = []
        score = 50  # Baseline

        # Business activity
        if businesses:
            new_businesses = sum(1 for b in businesses if b.get("months_old", 24) < 12)
            closed = sum(1 for b in businesses if b.get("status") == "closed")

            net_change = new_businesses - closed

            if net_change > 5:
                factors.append({
                    "category": "economic",
                    "description": f"Strong business growth: {new_businesses} new businesses opened recently",
                    "impact": 15
                })
                score += 15
            elif net_change > 0:
                factors.append({
                    "category": "economic",
                    "description": "Positive business activity trend",
                    "impact": 8
                })
                score += 8
            elif net_change < -3:
                factors.append({
                    "category": "economic",
                    "description": "Business closures outpacing openings - economic concern",
                    "impact": -10
                })
                score -= 10

        # Demographics
        if demographics:
            median_income = demographics.get("median_income", 0)
            sf_median = 120000  # Approximate SF median

            if median_income > sf_median * 1.3:
                factors.append({
                    "category": "economic",
                    "description": "High-income neighborhood (above SF average)",
                    "impact": 10
                })
                score += 10
            elif median_income < sf_median * 0.6:
                factors.append({
                    "category": "economic",
                    "description": "Lower income area - potential for appreciation or challenges",
                    "impact": 0  # Neutral - could go either way
                })

            # Income trend would be valuable here
            income_trend = demographics.get("income_trend")
            if income_trend == "rising":
                factors.append({
                    "category": "economic",
                    "description": "Rising incomes - gentrification indicator",
                    "impact": 12
                })
                score += 12

        return ScoreResult(
            score=max(0, min(100, score)),
            factors=factors,
            confidence="medium" if demographics else "low"
        )

    def _get_category(self, score: int) -> str:
        """Convert numeric score to category label."""
        if score >= 80:
            return "Excellent"
        elif score >= 65:
            return "Good"
        elif score >= 50:
            return "Fair"
        elif score >= 35:
            return "Below Average"
        else:
            return "Poor"

    def _get_recommendation(self, total: int, infra: ScoreResult,
                           safety: ScoreResult, econ: ScoreResult) -> str:
        """Generate investment recommendation."""
        if total >= 80 and safety.score >= 60:
            return "Strong Buy"
        elif total >= 65 and safety.score >= 50:
            return "Buy"
        elif total >= 50:
            return "Hold"
        elif total >= 35:
            return "Caution"
        else:
            return "Avoid"

    def _calculate_confidence(self, data: dict) -> str:
        """Determine confidence level based on data availability."""
        data_points = 0
        if data.get("permits"):
            data_points += 1
        if data.get("crimes"):
            data_points += 1
        if data.get("businesses"):
            data_points += 1
        if data.get("demographics"):
            data_points += 1

        if data_points >= 4:
            return "High"
        elif data_points >= 2:
            return "Medium"
        else:
            return "Low"

    def _get_highlights(self, data: dict) -> list[str]:
        """Generate nearby highlights for context."""
        highlights = []

        amenities = data.get("amenities", [])
        for a in amenities[:5]:
            if a.get("name"):
                highlights.append(f"{a['name']} ({a.get('type', 'amenity')})")

        return highlights if highlights else ["Full neighborhood analysis in report"]
