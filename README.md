# PropertyIQ

**AI-powered property investment analytics for San Francisco**

Get instant, data-driven investment insights for any SF property. Powered by real government data on permits, crime, and economic trends.

## Features

- **Property Investment Score (0-100)**: Weighted algorithm analyzing infrastructure, safety, and economic factors
- **Hyperlocal Analysis**: Data within 0.5 miles of any SF address
- **Government Data Sources**: SF DataSF, US Census, FRED economic data
- **Actionable Recommendations**: Buy, Hold, or Avoid guidance

## Quick Start

### Prerequisites
- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/propertyiq.git
cd propertyiq

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys (optional for MVP)
```

### Running the API

```bash
uvicorn api.main:app --reload
```

API will be available at `http://localhost:8000`

### Running the Frontend

```bash
python -m http.server 8080 --directory frontend
```

Open `http://localhost:8080` in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/health` | GET | Detailed health status |
| `/preview` | POST | Free preview (score range, top 2 factors) |
| `/analyze` | POST | Full paid analysis |

### Example Request

```bash
curl -X POST http://localhost:8000/preview \
  -H "Content-Type: application/json" \
  -d '{"address": "123 Market Street, San Francisco"}'
```

## Project Structure

```
propertyiq/
├── api/                    # FastAPI backend
│   ├── main.py            # API routes
│   ├── config.py          # Configuration
│   ├── scoring.py         # Scoring algorithm
│   └── data_sources.py    # External API integrations
├── frontend/              # Static web interface
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── data/                  # Local data storage
├── docs/                  # Documentation
├── tests/                 # Test suite
├── requirements.txt       # Python dependencies
└── .env.example          # Environment template
```

## Scoring Algorithm

PropertyIQ uses a weighted scoring algorithm:

| Category | Weight | Data Sources |
|----------|--------|--------------|
| Infrastructure | 40% | Building permits, transit, amenities |
| Safety | 35% | Crime data, trends, severity |
| Economic | 25% | Business activity, income, growth |

## Data Sources

All data comes from official government sources:
- **SF DataSF**: Building permits, police incidents, business registrations
- **US Census Bureau**: Demographics and income data (ACS 5-year estimates)
- **Federal Reserve (FRED)**: Economic indicators
- **OpenStreetMap**: Amenities via Overpass API

## Roadmap

- [x] MVP: SF single property analysis
- [ ] Payment integration (PayPal)
- [ ] Expand to Oakland/San Jose
- [ ] User accounts and saved searches
- [ ] Subscription plans
- [ ] ML-enhanced predictions
- [ ] PDF report export

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - see LICENSE file for details.

## Disclaimer

PropertyIQ provides data analysis and insights for educational purposes only. Our scores and recommendations are based on historical data patterns and should be used as one input among many in your investment decisions. Always consult with qualified financial and real estate professionals before making investment decisions.

---

Built with FastAPI, Bootstrap, and government open data.
