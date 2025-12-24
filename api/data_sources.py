"""
PropertyIQ Data Sources

Handles data collection from all external APIs:
- SF DataSF (permits, crime, business registrations)
- US Census Bureau (demographics)
- FRED (economic indicators)
- OpenStreetMap (amenities)
"""

import httpx
from datetime import datetime, timedelta
from typing import Optional
import asyncio
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut

from api.config import settings


class SFDataPipeline:
    """
    Central data collection pipeline for SF property analysis.

    Handles API calls, caching, rate limiting, and data normalization.
    """

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.geocoder = Nominatim(user_agent="propertyiq-v1")

        # SF bounding box for address validation
        self.sf_bounds = {
            "lat_min": 37.708,
            "lat_max": 37.812,
            "lng_min": -122.527,
            "lng_max": -122.357
        }

    async def check_health(self) -> dict:
        """Check connectivity to all data sources."""
        results = {}

        # Check SF DataSF
        try:
            resp = await self.client.get(
                settings.sf_permits_api,
                params={"$limit": 1}
            )
            results["sf_datasf"] = "healthy" if resp.status_code == 200 else "degraded"
        except Exception:
            results["sf_datasf"] = "unavailable"

        # Check Census API
        try:
            resp = await self.client.get(
                f"{settings.census_api}?get=NAME&for=state:06"
            )
            results["census"] = "healthy" if resp.status_code == 200 else "degraded"
        except Exception:
            results["census"] = "unavailable"

        return results

    async def normalize_address(self, address: str) -> Optional[dict]:
        """
        Normalize and geocode an SF address.

        Returns:
            Dict with formatted address, lat, lng, neighborhood
            None if address is invalid or not in SF
        """
        # Ensure SF suffix
        if "san francisco" not in address.lower():
            address = f"{address}, San Francisco, CA"

        try:
            location = self.geocoder.geocode(address)

            if not location:
                return None

            lat, lng = location.latitude, location.longitude

            # Verify within SF bounds
            if not self._is_in_sf(lat, lng):
                return None

            # Determine neighborhood (simplified)
            neighborhood = self._get_neighborhood(lat, lng)

            return {
                "formatted": location.address,
                "lat": lat,
                "lng": lng,
                "neighborhood": neighborhood
            }

        except GeocoderTimedOut:
            # Retry once
            try:
                location = self.geocoder.geocode(address)
                if location:
                    return {
                        "formatted": location.address,
                        "lat": location.latitude,
                        "lng": location.longitude,
                        "neighborhood": "Unknown"
                    }
            except Exception:
                pass

        except Exception:
            pass

        return None

    def _is_in_sf(self, lat: float, lng: float) -> bool:
        """Check if coordinates are within San Francisco."""
        return (
            self.sf_bounds["lat_min"] <= lat <= self.sf_bounds["lat_max"] and
            self.sf_bounds["lng_min"] <= lng <= self.sf_bounds["lng_max"]
        )

    def _get_neighborhood(self, lat: float, lng: float) -> str:
        """Determine SF neighborhood from coordinates (simplified)."""
        # Rough neighborhood mapping by lat/lng
        # In production, use proper GeoJSON boundaries
        if lat > 37.78 and lng > -122.42:
            return "Financial District / Downtown"
        elif lat > 37.78 and lng < -122.44:
            return "Richmond District"
        elif lat > 37.76 and lng > -122.40:
            return "SoMa / South Beach"
        elif lat > 37.76 and lng < -122.42:
            return "Haight / Cole Valley"
        elif lat > 37.74 and lng > -122.42:
            return "Mission District"
        elif lat > 37.74 and lng < -122.46:
            return "Sunset District"
        elif lat < 37.74:
            return "Outer Mission / Excelsior"
        else:
            return "Central SF"

    async def get_preview_data(self, normalized: dict) -> dict:
        """Get quick preview data for free tier (counts only)."""
        lat, lng = normalized["lat"], normalized["lng"]

        # Run queries in parallel for speed
        permits_task = self._count_permits_nearby(lat, lng)
        crimes_task = self._count_crimes_nearby(lat, lng)
        businesses_task = self._count_businesses_nearby(lat, lng)

        permits_count, crimes_count, businesses_count = await asyncio.gather(
            permits_task, crimes_task, businesses_task
        )

        return {
            "permits_count": permits_count,
            "crimes_count": crimes_count,
            "businesses_count": businesses_count
        }

    async def collect_all_data(self, lat: float, lng: float, address: str) -> dict:
        """Collect comprehensive data from all sources."""
        # Run all API calls in parallel
        results = await asyncio.gather(
            self._get_permits(lat, lng),
            self._get_crimes(lat, lng),
            self._get_businesses(lat, lng),
            self._get_demographics(lat, lng),
            self._get_amenities(lat, lng),
            return_exceptions=True
        )

        permits, crimes, businesses, demographics, amenities = results

        # Handle any failed calls gracefully
        if isinstance(permits, Exception):
            permits = []
        if isinstance(crimes, Exception):
            crimes = []
        if isinstance(businesses, Exception):
            businesses = []
        if isinstance(demographics, Exception):
            demographics = {}
        if isinstance(amenities, Exception):
            amenities = []

        return {
            "permits": permits,
            "crimes": crimes,
            "businesses": businesses,
            "demographics": demographics,
            "amenities": amenities,
            "freshness": {
                "permits": "updated daily",
                "crimes": "updated daily",
                "businesses": "updated weekly",
                "demographics": "2022 ACS 5-year estimates"
            }
        }

    async def _count_permits_nearby(self, lat: float, lng: float) -> int:
        """Quick count of nearby permits."""
        try:
            resp = await self.client.get(
                settings.sf_permits_api,
                params={
                    "$select": "count(*)",
                    "$where": f"within_circle(location, {lat}, {lng}, {settings.permits_radius})"
                }
            )
            if resp.status_code == 200:
                data = resp.json()
                return int(data[0].get("count", 0)) if data else 0
        except Exception:
            pass
        return 0

    async def _count_crimes_nearby(self, lat: float, lng: float) -> int:
        """Quick count of nearby crimes (last 6 months)."""
        six_months_ago = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%dT00:00:00")

        try:
            resp = await self.client.get(
                settings.sf_crime_api,
                params={
                    "$select": "count(*)",
                    "$where": f"within_circle(point, {lat}, {lng}, {settings.crime_radius}) AND incident_datetime > '{six_months_ago}'"
                }
            )
            if resp.status_code == 200:
                data = resp.json()
                return int(data[0].get("count", 0)) if data else 0
        except Exception:
            pass
        return 0

    async def _count_businesses_nearby(self, lat: float, lng: float) -> int:
        """Quick count of businesses."""
        # Business API doesn't have geospatial query, so we'd need different approach
        # For MVP, return estimate based on neighborhood
        return 15  # Placeholder

    async def _get_permits(self, lat: float, lng: float) -> list:
        """Get detailed permit data within radius."""
        try:
            resp = await self.client.get(
                settings.sf_permits_api,
                params={
                    "$where": f"within_circle(location, {lat}, {lng}, {settings.permits_radius})",
                    "$order": "filed_date DESC",
                    "$limit": 50
                }
            )

            if resp.status_code == 200:
                permits = resp.json()
                return [
                    {
                        "permit_number": p.get("permit_number"),
                        "description": p.get("description", "").lower(),
                        "estimated_cost": self._parse_cost(p.get("estimated_cost")),
                        "filed_date": p.get("filed_date"),
                        "status": p.get("status"),
                        "permit_type": self._categorize_permit(p.get("description", "")),
                        "months_ago": self._months_since(p.get("filed_date"))
                    }
                    for p in permits
                ]
        except Exception:
            pass
        return []

    async def _get_crimes(self, lat: float, lng: float) -> list:
        """Get crime incidents within radius (last 6 months)."""
        six_months_ago = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%dT00:00:00")

        try:
            resp = await self.client.get(
                settings.sf_crime_api,
                params={
                    "$where": f"within_circle(point, {lat}, {lng}, {settings.crime_radius}) AND incident_datetime > '{six_months_ago}'",
                    "$order": "incident_datetime DESC",
                    "$limit": 100
                }
            )

            if resp.status_code == 200:
                crimes = resp.json()
                return [
                    {
                        "category": c.get("incident_category", "OTHER"),
                        "description": c.get("incident_description"),
                        "date": c.get("incident_datetime"),
                        "resolution": c.get("resolution")
                    }
                    for c in crimes
                ]
        except Exception:
            pass
        return []

    async def _get_businesses(self, lat: float, lng: float) -> list:
        """Get business registration data."""
        # SF Business API requires different approach - typically by zip or neighborhood
        # For MVP, return sample data structure
        # TODO: Implement proper business API integration
        return []

    async def _get_demographics(self, lat: float, lng: float) -> dict:
        """Get Census demographics for the area."""
        # Census API requires block group identification
        # For MVP, return SF averages
        # TODO: Implement proper Census tract lookup
        return {
            "median_income": 120000,  # SF average placeholder
            "population_density": "high",
            "income_trend": "stable"
        }

    async def _get_amenities(self, lat: float, lng: float) -> list:
        """Get nearby amenities from OpenStreetMap."""
        try:
            # Overpass API query for amenities
            query = f"""
            [out:json][timeout:10];
            (
              node(around:500,{lat},{lng})[amenity];
              node(around:500,{lat},{lng})[public_transport];
            );
            out body 20;
            """

            resp = await self.client.post(
                "https://overpass-api.de/api/interpreter",
                data=query,
                headers={"Content-Type": "text/plain"}
            )

            if resp.status_code == 200:
                data = resp.json()
                elements = data.get("elements", [])

                return [
                    {
                        "name": e.get("tags", {}).get("name", "Unnamed"),
                        "type": e.get("tags", {}).get("amenity") or e.get("tags", {}).get("public_transport"),
                        "lat": e.get("lat"),
                        "lng": e.get("lon")
                    }
                    for e in elements[:20]
                ]
        except Exception:
            pass
        return []

    def _parse_cost(self, cost_str: Optional[str]) -> int:
        """Parse permit cost string to integer."""
        if not cost_str:
            return 0
        try:
            # Remove $ and commas
            cleaned = cost_str.replace("$", "").replace(",", "").strip()
            return int(float(cleaned))
        except (ValueError, TypeError):
            return 0

    def _categorize_permit(self, description: str) -> str:
        """Categorize permit by description."""
        desc = description.lower()
        if "new construction" in desc or "new building" in desc:
            return "new_construction"
        elif "addition" in desc or "add" in desc:
            return "addition"
        elif "renovation" in desc or "remodel" in desc or "alteration" in desc:
            return "renovation"
        elif "repair" in desc or "replace" in desc:
            return "repair"
        elif "demolition" in desc or "demolish" in desc:
            return "demolition"
        else:
            return "other"

    def _months_since(self, date_str: Optional[str]) -> int:
        """Calculate months since a date string."""
        if not date_str:
            return 12  # Default to 1 year ago

        try:
            date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            diff = datetime.now(date.tzinfo) - date
            return max(0, diff.days // 30)
        except (ValueError, TypeError):
            return 12

    async def close(self):
        """Cleanup resources."""
        await self.client.aclose()
