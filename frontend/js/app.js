/**
 * PropertyIQ Frontend Application
 *
 * Handles address input, API calls, and result display.
 */

// Configuration
const CONFIG = {
    apiBaseUrl: window.location.hostname === 'localhost'
        ? 'http://localhost:8000'
        : '/api',  // Production: same origin
    reportPrice: 15.00
};

// DOM Elements
const elements = {
    addressForm: document.getElementById('addressForm'),
    addressInput: document.getElementById('address'),
    analyzeBtn: document.getElementById('analyzeBtn'),
    loadingOverlay: document.getElementById('loadingOverlay'),
    previewModal: new bootstrap.Modal(document.getElementById('previewModal')),
    previewContent: document.getElementById('previewContent'),
    resultsModal: new bootstrap.Modal(document.getElementById('resultsModal')),
    resultsContent: document.getElementById('resultsContent')
};

// State
let currentAddress = '';
let currentPreview = null;

/**
 * Initialize application
 */
function init() {
    elements.addressForm.addEventListener('submit', handleAddressSubmit);

    // Enable address autocomplete if Google Places available
    if (typeof google !== 'undefined' && google.maps && google.maps.places) {
        initAutocomplete();
    }
}

/**
 * Initialize Google Places autocomplete
 */
function initAutocomplete() {
    const autocomplete = new google.maps.places.Autocomplete(elements.addressInput, {
        types: ['address'],
        componentRestrictions: { country: 'us' },
        bounds: new google.maps.LatLngBounds(
            new google.maps.LatLng(37.708, -122.527),
            new google.maps.LatLng(37.812, -122.357)
        )
    });

    autocomplete.addListener('place_changed', () => {
        const place = autocomplete.getPlace();
        if (place.formatted_address) {
            elements.addressInput.value = place.formatted_address;
        }
    });
}

/**
 * Handle address form submission
 */
async function handleAddressSubmit(e) {
    e.preventDefault();

    const address = elements.addressInput.value.trim();
    if (!address) {
        showError('Please enter a valid address');
        return;
    }

    currentAddress = address;
    await getPreview(address);
}

/**
 * Get property preview (free tier)
 */
async function getPreview(address) {
    showLoading(true);

    try {
        const response = await fetch(`${CONFIG.apiBaseUrl}/preview`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ address })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to analyze address');
        }

        const preview = await response.json();
        currentPreview = preview;
        showPreview(preview);

    } catch (error) {
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display preview modal
 */
function showPreview(preview) {
    const categoryClass = getCategoryClass(preview.score_category);

    elements.previewContent.innerHTML = `
        <div class="text-center mb-4">
            <h6 class="text-muted mb-2">${preview.normalized_address}</h6>
            <div class="preview-score">${preview.score_preview}</div>
            <div class="preview-category ${categoryClass}">${preview.score_category}</div>
        </div>

        <h6 class="mb-3">Preview Insights:</h6>
        <ul class="preview-factors">
            ${preview.teaser_factors.map(f => `<li>${f}</li>`).join('')}
            <li class="text-muted">+ More insights in full report...</li>
        </ul>

        <hr>

        <div class="text-center">
            <p class="mb-3">
                <strong>Get the full analysis for $${CONFIG.reportPrice.toFixed(2)}</strong>
            </p>
            <p class="text-muted small mb-4">
                Includes detailed scoring, risk factors, opportunities, and investment recommendation.
            </p>
            <button class="btn btn-primary btn-lg" onclick="purchaseReport()">
                Get Full Report - $${CONFIG.reportPrice.toFixed(2)}
            </button>
            <p class="text-muted small mt-2">
                Secure payment via PayPal
            </p>
        </div>
    `;

    elements.previewModal.show();
}

/**
 * Handle report purchase
 */
async function purchaseReport() {
    // For development, skip payment and show results directly
    // In production, integrate PayPal here

    if (CONFIG.apiBaseUrl.includes('localhost')) {
        // Development mode - get full analysis without payment
        elements.previewModal.hide();
        await getFullAnalysis(currentAddress);
    } else {
        // Production mode - redirect to PayPal
        // TODO: Implement PayPal checkout flow
        alert('Payment integration coming soon!');
    }
}

/**
 * Get full property analysis
 */
async function getFullAnalysis(address) {
    showLoading(true);

    try {
        const response = await fetch(`${CONFIG.apiBaseUrl}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ address })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Analysis failed');
        }

        const analysis = await response.json();
        showResults(analysis);

    } catch (error) {
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

/**
 * Display full results modal
 */
function showResults(analysis) {
    const recClass = getRecommendationClass(analysis.recommendation);

    elements.resultsContent.innerHTML = `
        <div class="results-header">
            <h6 class="mb-3">${analysis.normalized_address}</h6>
            <div class="results-score">${analysis.score}</div>
            <div class="text-muted">${analysis.score_category}</div>
            <div class="results-recommendation ${recClass}">
                ${analysis.recommendation}
            </div>
        </div>

        <div class="component-scores">
            <div class="component-score">
                <div class="component-value">${analysis.infrastructure_score}</div>
                <div class="component-label">Infrastructure</div>
            </div>
            <div class="component-score">
                <div class="component-value">${analysis.safety_score}</div>
                <div class="component-label">Safety</div>
            </div>
            <div class="component-score">
                <div class="component-value">${analysis.economic_score}</div>
                <div class="component-label">Economic</div>
            </div>
        </div>

        <div class="row">
            <div class="col-md-6">
                <h5 class="mb-3">Key Factors</h5>
                <ul class="factors-list">
                    ${analysis.top_factors.map(f => `
                        <li>
                            <div class="factor-icon ${f.impact > 0 ? 'positive' : f.impact < 0 ? 'negative' : 'neutral'}">
                                ${f.impact > 0 ? '↑' : f.impact < 0 ? '↓' : '→'}
                            </div>
                            <div>
                                <strong>${f.category}</strong><br>
                                ${f.description}
                            </div>
                        </li>
                    `).join('')}
                </ul>
            </div>
            <div class="col-md-6">
                ${analysis.risk_factors.length > 0 ? `
                    <h5 class="mb-3 text-danger">Risk Factors</h5>
                    <ul class="list-group mb-4">
                        ${analysis.risk_factors.map(r => `
                            <li class="list-group-item list-group-item-danger">${r}</li>
                        `).join('')}
                    </ul>
                ` : ''}

                ${analysis.opportunities.length > 0 ? `
                    <h5 class="mb-3 text-success">Opportunities</h5>
                    <ul class="list-group">
                        ${analysis.opportunities.map(o => `
                            <li class="list-group-item list-group-item-success">${o}</li>
                        `).join('')}
                    </ul>
                ` : ''}
            </div>
        </div>

        <hr>

        <div class="row text-muted small">
            <div class="col-md-6">
                <strong>Neighborhood:</strong> ${analysis.neighborhood}<br>
                <strong>Confidence:</strong> ${analysis.confidence_level}
            </div>
            <div class="col-md-6">
                <strong>Data Sources:</strong><br>
                ${Object.entries(analysis.data_freshness).map(([k, v]) => `${k}: ${v}`).join('<br>')}
            </div>
        </div>

        <div class="alert alert-secondary mt-4 small">
            <strong>Disclaimer:</strong> This analysis is for educational purposes only and does not constitute investment advice.
            Always conduct your own due diligence and consult with qualified professionals before making investment decisions.
        </div>
    `;

    elements.resultsModal.show();
}

/**
 * Helper functions
 */
function showLoading(show) {
    elements.loadingOverlay.classList.toggle('d-none', !show);
}

function showError(message) {
    alert(message);  // Simple for MVP, upgrade to toast notifications
}

function getCategoryClass(category) {
    const classes = {
        'Excellent': 'text-success',
        'Good': 'text-primary',
        'Fair': 'text-warning',
        'Below Average': 'text-orange',
        'Poor': 'text-danger'
    };
    return classes[category] || '';
}

function getRecommendationClass(rec) {
    const classes = {
        'Strong Buy': 'recommendation-strong-buy',
        'Buy': 'recommendation-buy',
        'Hold': 'recommendation-hold',
        'Caution': 'recommendation-caution',
        'Avoid': 'recommendation-avoid'
    };
    return classes[rec] || '';
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', init);
