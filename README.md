# BuySure
### Evidence-Led Product Intelligence for Smarter Buying in India.

**BuySure** is an India-first, full-stack product intelligence platform designed to help consumers make more informed purchasing decisions through structured product research, marketplace price intelligence, explainable review analysis, and intelligent product comparisons.

Instead of switching between multiple shopping platforms, manually comparing specifications, and spending hours reading customer reviews, BuySure brings relevant product information and decision-making insights into one unified experience.

The platform combines marketplace-specific integrations, a curated product catalogue, multilingual aspect-based review analysis, customizable product scoring, and preference-based recommendations.

> **The idea behind BuySure is simple: Don't just show people what to buy. Help them understand why a product is worth buying — and where its limitations lie.**

**Created and developed by Manjeet Kumar.**

[Live Demo](https://buy-sure.vercel.app) | [GitHub Repository](https://github.com/Manjeet-777/buy-sure)

---

## 1. The Problem We're Solving

Online shopping has made purchasing products easier, but making the right purchasing decision is still unnecessarily complicated.

Consumers frequently encounter problems such as:

- **Fragmented product information:** Specifications, prices, and product details are scattered across different marketplaces.
- **Review overload:** Thousands of customer reviews make it difficult to identify recurring strengths and weaknesses.
- **Misleading review signals:** Overall ratings often fail to communicate specific problems with battery life, performance, durability, sound quality, or display quality.
- **Difficult product comparisons:** Comparing several products against individual requirements requires considerable manual research.
- **Unclear recommendations:** Consumers need recommendations based on their priorities, not simply popularity or promotional rankings.

BuySure was initiated to address these challenges through a unified, evidence-oriented product research and intelligence system.

## 2. What BuySure Brings to the Table

BuySure is built around five major capabilities.

### A. Multi-Marketplace Product Intelligence

A marketplace-aware product resolution system that accepts product URLs, validates their origin, identifies the marketplace, extracts product identifiers, and uses the corresponding connector to retrieve available product information.

Supported marketplace domains:

| Marketplace | Integration approach |
|---|---|
| Flipkart | Official Affiliate API connector |
| Amazon India | Creators API with OAuth 2.0 |
| Myntra | Connector architecture / pending access |
| Meesho | Connector architecture / pending access |
| Croma | Connector architecture / pending access |
| Reliance Digital | Connector architecture / pending access |

The system uses independent marketplace connectors and a centralized registry, making additional marketplace integrations easier to introduce.

**Important:** A supported marketplace domain does not automatically mean its live API is available. Actual data retrieval depends on credentials, provider permissions, and connector configuration.

### B. Product & Price Intelligence

Product information is organized to make research easier and more meaningful.

Capabilities include:

- Structured product identification and metadata resolution.
- Marketplace-specific product listings.
- Available pricing snapshots and source information.
- Price observations and historical data where records are available.
- Product information provenance and retrieval timestamps.
- Transparent handling of unavailable product information.

BuySure does not invent historical prices or represent unavailable data as live marketplace information.

### C. Multilingual, Aspect-Based Review Intelligence

One of the central engineering components of BuySure is its review intelligence engine.

Rather than relying exclusively on an overall star rating, the system examines review text and identifies product-specific aspects.

Current review analysis supports English, Hindi, and Hinglish.

Examples of analyzed aspects include:

| Product category | Important review aspects |
|---|---|
| Smartphones | Battery, Camera, Performance, Heating, Display, Charging, Software |
| Monitors | Display Quality, Refresh Rate, Response Time, Brightness, Ergonomics |
| Headphones | Sound Quality, ANC, Comfort, Battery, Microphone, Durability |

The engine identifies:

- Positive and negative product feedback.
- Aspect-level strengths and weaknesses.
- Recurring customer complaints.
- Complaint severity.
- Supporting review evidence.
- Evidence coverage and confidence indicators.

The current implementation uses a deterministic, multilingual lexicon-based analysis engine (`lexicon-multilingual-v2`). It is designed for transparent, interpretable analysis rather than claiming an unimplemented generative AI model.

### D. Explainable Product Scoring & Smart Comparison

BuySure provides a category-aware product quality scoring mechanism.

Its intelligence engine includes:

- Explainable product quality scores on a 0–100 scale.
- Category-specific evaluation weights.
- Customizable scoring priorities.
- Aspect-level score breakdowns.
- Evidence-based product trade-offs.
- Side-by-side comparison of two or three products within the same category.

For example, a smartphone buyer prioritizing battery life should be able to evaluate products differently from someone prioritizing camera performance.

The comparison engine supports configurable weights so recommendations can reflect individual purchasing priorities.

### E. Preference-Based Recommendations & Alternatives

BuySure extends beyond conventional product comparison.

The recommendation engine considers:

- Product category.
- User-selected priorities.
- Category-specific scoring weights.
- Available review intelligence.
- Product strengths and weaknesses.

It also identifies alternative products and explains relevant differences, helping consumers understand which options better match their requirements.

### F. Product-Matched YouTube Research

BuySure integrates the YouTube Data API v3 to discover relevant product videos.

Supported video discovery categories include:

- Product unboxing.
- Detailed product reviews.
- Camera and performance tests.
- Battery tests.
- Gaming performance.
- Long-term usage reviews.

Product-matched video results are cached to reduce unnecessary external API requests.

---

## 3. How BuySure Works

The platform follows a structured product research workflow.

**Step 1 — Submit a product URL**

The user provides a product link from a supported marketplace.

**Step 2 — Validate and identify**

BuySure validates the URL, checks the marketplace domain against its allowlist, extracts the appropriate product identifier, and identifies the connector.

**Step 3 — Retrieve available product evidence**

The backend queries the configured authorized marketplace integration or uses available database-backed product information.

**Step 4 — Analyze product intelligence**

Available review evidence is processed to identify relevant aspects, positive and negative patterns, recurring complaints, and product trade-offs.

**Step 5 — Explore and compare**

Users can inspect the product dashboard, pricing evidence, review intelligence, product scores, alternative products, and relevant video content.

**Step 6 — Make an informed decision**

The user receives structured information and explainable insights to support their purchasing decision.

---

## 4. Technology Stack

BuySure is developed using a modular full-stack architecture.

| Layer | Technologies |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript |
| UI & Styling | Tailwind CSS, Lucide Icons |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy 2.0 |
| Database Migrations | Alembic |
| API Communication | HTTPX |
| Product Intelligence | Multilingual lexicon-based review analysis |
| External Integrations | Flipkart Affiliate API, Amazon Creators API, YouTube Data API v3 |
| Testing | Pytest, Vitest, React Testing Library |
| Code Quality | TypeScript, ESLint |

### Architectural Approach

BuySure follows a **Modular Monolith Architecture**.

Instead of introducing unnecessary distributed services, the backend organizes its responsibilities into independent modules with clear boundaries.

This provides a practical balance between maintainability, extensibility, and deployment simplicity.

---

## 5. Engineering & Technical Highlights

The project involves more than building a product-search interface. Several engineering considerations have been incorporated into its architecture.

### Security & Reliability

- Strict HTTPS-only product URL validation.
- Marketplace domain allowlisting.
- Server-Side Request Forgery (SSRF) mitigation.
- Safe outbound HTTP clients and trusted API host validation.
- Redirect restrictions for external requests.
- Request timeout and payload-size limits.
- Inbound and outbound rate limiting.
- Controlled CORS configuration.
- Centralized application logging.
- Separate health, liveness, and readiness endpoints.

### Data Integrity & Provenance

- Structured product and marketplace records.
- Source-aware product information.
- Review-source classification.
- Duplicate review detection.
- Explicit simulated-data labelling.
- Timestamped data records.
- Database-backed product and video caching.
- Versioned database migrations.

### Maintainable Architecture

- Independent marketplace connector implementations.
- Centralized connector registry.
- Normalized product response schemas.
- Separate review analysis, scoring, comparison, and recommendation services.
- Reusable frontend components.
- Dedicated API routes for different product intelligence capabilities.

---

## 6. Data Transparency: An Important Design Principle

BuySure distinguishes between real-world information, user-provided evidence, and prototype datasets.

This distinction is essential to maintaining trustworthy product intelligence.

| Data classification | Meaning |
|---|---|
| VERIFIED_PRODUCT_INFORMATION | Curated product information with source provenance |
| AUTHORIZED_API | Data retrieved through an authorized API |
| LICENSED_DATASET | Information obtained through a licensed dataset |
| USER_PROVIDED_REVIEWS | Reviews supplied by the user |
| SIMULATED_TEST_REVIEWS | Test review data used for prototype evaluation |

The curated catalogue includes manufacturer-verified product specifications and explicitly labelled simulated review datasets for demonstrating the intelligence pipeline.

**Simulated review insights must not be interpreted as real customer feedback.**

Similarly, the quality score and evidence-confidence measure are separate. The current evidence-confidence indicator is not a statistically calibrated probability.

The objective is to make the origin and limitations of information visible rather than presenting every result as verified live data.

---

## 7. Project Structure

The repository is organized into frontend and backend applications.

```text
buy-sure/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   └── routes/
│   │   │
│   │   ├── connectors/
│   │   │   └── marketplaces/
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging.py
│   │   │   ├── rate_limit.py
│   │   │   └── security.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── seed/
│   │
│   ├── alembic/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   │
│   └── package.json
│
├── .env.example
└── README.md
```

---

## 8. Getting Started

Follow these steps to run BuySure locally.

### Prerequisites

- Python
- Node.js and npm
- Git
- Marketplace/API credentials for integrations that require authorization

### 1. Clone the Repository

```bash
git clone https://github.com/Manjeet-777/buy-sure.git

cd buy-sure
```

### 2. Configure Environment Variables

Create the root environment file:

```bash
cp .env.example .env
```

Configure the relevant variables according to your integration access.

Important variables include:

```env
DATABASE_URL=sqlite:///./buysure_dev.db

FLIPKART_ENABLED=false
FLIPKART_AFFILIATE_ID=
FLIPKART_AFFILIATE_TOKEN=

AMAZON_ENABLED=false
AMAZON_ANALYSIS_APPROVED=false
AMAZON_ASSOCIATE_TAG=
AMAZON_CREATORS_CREDENTIAL_ID=
AMAZON_CREATORS_CREDENTIAL_SECRET=
AMAZON_CREATORS_VERSION=

YOUTUBE_API_KEY=
```

Never commit API credentials or secret environment files.

### 3. Start the Backend

```bash
cd backend

python3 -m venv .venv

source .venv/bin/activate

pip install -r requirements.txt

python -m app.seed.seed_v2_importer

uvicorn app.main:app --reload --port 8000
```

The backend API will be accessible at:

`http://localhost:8000`

FastAPI interactive documentation:

`http://localhost:8000/docs`

### 4. Start the Frontend

Open another terminal:

```bash
cd frontend

npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Open the application:

`http://localhost:3000`

---

## 9. API Overview

Some of the key backend endpoints include:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Application and connector health |
| `GET /health/live` | Application liveness |
| `GET /health/ready` | Database readiness |
| `GET /api/v1/marketplaces` | Supported marketplace information |
| `POST /api/v1/products/resolve` | Product URL validation and resolution |
| `GET /api/v1/catalog` | Curated product catalogue |
| `POST /api/v1/products/analyze-reviews` | Review analysis |
| `POST /api/v1/products/ingest-reviews` | Review ingestion and analysis |
| `GET /api/v1/catalog/{id}/score` | Product quality scoring |
| `POST /api/v1/products/compare` | Product comparison |
| `POST /api/v1/products/recommend` | Preference-based recommendations |
| `GET /api/v1/catalog/{id}/alternatives` | Alternative product discovery |
| `GET /api/v1/products/{id}/videos` | Product-matched video discovery |

---

## 10. Testing & Quality Assurance

Testing is incorporated across the backend and frontend.

**Backend**
- Pytest-based API and service testing.
- Marketplace connector validation.
- URL security and validation testing.
- Review analysis and scoring tests.
- Database and integration behaviour testing.

**Frontend**
- Vitest.
- React Testing Library.
- TypeScript type checking.
- ESLint.

Run the available test suites:

```bash
# Backend
cd backend
pytest
```

```bash
# Frontend
cd frontend

npm test
npm run lint
npx tsc --noEmit
```

---

## 11. Current Development Priorities

BuySure is being developed with an emphasis on moving from a working prototype toward a dependable, real-world product intelligence application.

Key areas of continued development include:

- Expanding authorized live marketplace data access.
- Improving real-time product metadata and price retrieval.
- Extending review data coverage through permitted sources.
- Strengthening multilingual review analysis.
- Improving evidence quality and scoring evaluation.
- Expanding marketplace connector availability.
- Improving deployment, monitoring, and operational reliability.

Marketplace access and feature availability depend on external provider authorization and API capabilities.

---

## 12. The Initiative Behind BuySure

BuySure started with a practical observation: consumers have access to enormous amounts of product information, but they still have to do most of the work themselves to understand it.

The goal was to build something that goes beyond a conventional price-comparison website.

I wanted to develop a system that could bring together:

- Full-stack product development.
- API integration and modular backend architecture.
- Structured data management and provenance.
- Multilingual review intelligence.
- Explainable scoring and recommendation systems.
- Application security and reliability.
- A user-focused, responsive interface.

The project has involved designing the system, building its frontend and backend, implementing marketplace connector architecture, developing product intelligence services, integrating external APIs, working through database and deployment challenges, and continuously testing and refining the application.

**BuySure represents an effort to turn a common consumer problem into a complete, extensible software product.**

---

## Author

**Manjeet Kumar**

Full-Stack Development | AI/ML | Product Engineering

[GitHub](https://github.com/Manjeet-777)

---

*BuySure — Research better. Compare smarter. Buy with confidence.*
