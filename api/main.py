"""
PropertyIQ API - Main FastAPI Application

Hyperlocal real estate analytics for San Francisco property investors.
Provides investment scoring based on government data including:
- Building permits (construction activity)
- Crime data (safety trends)
- Census demographics (economic health)
- Business registrations (economic vitality)
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Optional
import os

from api.scoring import PropertyScorer
from api.data_sources import SFDataPipeline
from api.config import settings

app = FastAPI(
    title="PropertyIQ",
    description="AI-powered property investment analytics for San Francisco",
    version="0.1.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
scorer = PropertyScorer()
data_pipeline = SFDataPipeline()


class PropertyRequest(BaseModel):
    """Request model for property analysis."""
    address: str = Field(..., min_length=5, description="San Francisco property address")


class PropertyPreview(BaseModel):
    """Free preview response before payment."""
    address: str
    normalized_address: str
    score_preview: int  # Rough score range (e.g., 70-80)
    score_category: str  # "Excellent", "Good", "Fair", "Poor"
    teaser_factors: list[str]  # Top 2 factors shown free
    requires_payment: bool = True
    price_usd: float = 15.00


class PropertyAnalysis(BaseModel):
    """Full paid analysis response."""
    address: str
    normalized_address: str
    coordinates: dict  # lat, lng

    # Overall Score
    score: int = Field(..., ge=0, le=100)
    score_category: str
    recommendation: str  # "Strong Buy", "Buy", "Hold", "Avoid"

    # Component Scores
    infrastructure_score: int
    safety_score: int
    economic_score: int

    # Insights
    top_factors: list[dict]  # Top 3 factors with explanations
    risk_factors: list[str]
    opportunities: list[str]

    # Data Context
    data_freshness: dict  # When each data source was last updated
    confidence_level: str  # "High", "Medium", "Low"

    # Neighborhood Context
    neighborhood: str
    nearby_highlights: list[str]


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "PropertyIQ",
        "status": "operational",
        "version": "0.1.0",
        "coverage": "San Francisco, CA"
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "api": "healthy",
        "database": "healthy",
        "data_sources": await data_pipeline.check_health()
    }


@app.post("/preview", response_model=PropertyPreview)
async def preview_property(request: PropertyRequest):
    """
    Get a free preview of property analysis.
    Shows score range and top 2 factors to entice purchase.
    """
    try:
        # Validate SF address
        normalized = await data_pipeline.normalize_address(request.address)
        if not normalized:
            raise HTTPException(
                status_code=400,
                detail="Could not find this address in San Francisco. Please check and try again."
            )

        # Get quick preview data (cached if possible)
        preview_data = await data_pipeline.get_preview_data(normalized)
        preview_score = scorer.calculate_preview_score(preview_data)

        return PropertyPreview(
            address=request.address,
            normalized_address=normalized["formatted"],
            score_preview=preview_score["range_midpoint"],
            score_category=preview_score["category"],
            teaser_factors=preview_score["top_factors"][:2],
            requires_payment=True,
            price_usd=settings.report_price
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


@app.post("/analyze", response_model=PropertyAnalysis)
async def analyze_property(request: PropertyRequest, payment_token: Optional[str] = None):
    """
    Full property analysis (requires payment verification).
    Returns comprehensive investment scoring and insights.
    """
    # TODO: Verify payment_token with PayPal
    # For development, skip payment verification
    if settings.app_env == "production" and not payment_token:
        raise HTTPException(
            status_code=402,
            detail="Payment required for full analysis"
        )

    try:
        # Normalize and geocode address
        normalized = await data_pipeline.normalize_address(request.address)
        if not normalized:
            raise HTTPException(
                status_code=400,
                detail="Invalid San Francisco address"
            )

        # Collect all data
        property_data = await data_pipeline.collect_all_data(
            lat=normalized["lat"],
            lng=normalized["lng"],
            address=normalized["formatted"]
        )

        # Calculate scores
        analysis = scorer.analyze(property_data)

        return PropertyAnalysis(
            address=request.address,
            normalized_address=normalized["formatted"],
            coordinates={"lat": normalized["lat"], "lng": normalized["lng"]},
            score=analysis["total_score"],
            score_category=analysis["category"],
            recommendation=analysis["recommendation"],
            infrastructure_score=analysis["infrastructure"]["score"],
            safety_score=analysis["safety"]["score"],
            economic_score=analysis["economic"]["score"],
            top_factors=analysis["top_factors"],
            risk_factors=analysis["risk_factors"],
            opportunities=analysis["opportunities"],
            data_freshness=property_data["freshness"],
            confidence_level=analysis["confidence"],
            neighborhood=normalized.get("neighborhood", "Unknown"),
            nearby_highlights=analysis["highlights"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
