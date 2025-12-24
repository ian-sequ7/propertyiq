# PropertyIQ

Hyperlocal real estate analytics platform for San Francisco property investors.

## Architecture

```
propertyiq/
├── api/                    # FastAPI backend
│   ├── main.py            # API endpoints (/preview, /analyze)
│   ├── config.py          # Settings & environment config
│   ├── scoring.py         # PropertyScorer algorithm
│   └── data_sources.py    # SFDataPipeline - external API integration
├── frontend/              # Static HTML/CSS/JS
│   ├── index.html         # Landing page + modals
│   ├── css/style.css      # Styles
│   └── js/app.js          # Frontend logic
├── data/                  # Local data storage
│   ├── cache/             # Cached API responses
│   └── raw/               # Raw data dumps
├── scripts/               # Utility scripts
├── tests/                 # Test suite
└── docs/                  # Planning docs (from archive)
```

## Core Components

### Scoring Algorithm (api/scoring.py)
Weighted scoring: Infrastructure (40%) + Safety (35%) + Economic (25%)
- No ML initially - simple weighted algorithm
- Outputs 0-100 score with Buy/Hold/Avoid recommendation
- Each component has sub-factors with impact weights

### Data Pipeline (api/data_sources.py)
Collects from 5+ sources:
- **SF DataSF**: Permits, crime, business registrations
- **Census API**: Demographics, income
- **FRED**: Economic indicators
- **OpenStreetMap**: Amenities via Overpass API

### API Endpoints
- `GET /` - Health check
- `POST /preview` - Free preview (score range + 2 factors)
- `POST /analyze` - Full paid analysis

## Development

```bash
# Setup
cd propertyiq
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Run API
uvicorn api.main:app --reload

# Frontend: serve frontend/ directory
python -m http.server 8080 --directory frontend
```

## External APIs

| Source | URL | Auth | Rate Limit |
|--------|-----|------|------------|
| SF Permits | data.sfgov.org/resource/i98e-djp9 | None | 1000/day |
| SF Crime | data.sfgov.org/resource/wg3w-h783 | None | 1000/day |
| SF Business | data.sfgov.org/resource/g8m3-pdis | None | 1000/day |
| Census ACS | api.census.gov/data/2022/acs/acs5 | None | 500/day |
| FRED | api.stlouisfed.org | API Key | 120/min |
| Overpass | overpass-api.de | None | 10000/day |

## Scoring Weights

```python
# Infrastructure (40%)
- Nearby permits by value: high-value construction = positive
- Permit recency: recent activity weighted higher
- Transit accessibility
- Amenity density

# Safety (35%)
- Crime severity: violent > property > quality-of-life
- 6-month trends: improving vs declining
- Incident density per sq mile

# Economic (25%)
- Net business openings (new - closed)
- Income levels vs SF median
- Gentrification indicators
```

## MVP Scope (30-day target)

### Included
- SF addresses only
- Single property analysis
- Pay-per-report ($15)
- Basic scoring algorithm
- Free preview to entice purchase

### Excluded (Future)
- User accounts/dashboards
- Subscription plans
- Multiple cities
- ML predictions
- PDF report export

## Testing

```bash
# Test addresses for validation
Pacific Heights: "2800 Pacific Avenue, SF"  # Should score high
Mission: "3000 Mission Street, SF"          # Mid-range
SOMA: "500 Folsom Street, SF"               # New development area
```

## Deployment

- **Frontend**: Netlify (free tier)
- **Backend**: Railway (free tier) or PythonAnywhere
- **Database**: SQLite for MVP, PostgreSQL for scale
- **Payments**: PayPal ($0 setup, 2.9% + $0.30 fee)

## Revenue Model

- $15/report (MVP)
- Target: 30 reports/month = $450
- Break-even: ~7 reports covers $100 budget
