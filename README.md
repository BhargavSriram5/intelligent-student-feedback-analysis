# Intelligent Student Feedback Analysis System Using NLP

A full-stack, production-grade Flask web application that empowers university students to submit 100% anonymous feedback on faculty and courses while providing academic administrators with live, aspect-level NLP insights on an executive dashboard.

## Live Demo

Deployed on Vercel: https://intelligent-student-feedback-analys.vercel.app/

---

## Key Features

1. **Anonymous Feedback Submission**
   - Faculty & Course dropdowns, optional 1–5 star rating, and a 15–1,000 character feedback textarea with a live counter.
   - Strict privacy: **zero** personal identifiable information (PII) is captured (no student names, IDs, emails, or IP addresses).
   - Instant post-submission card showing detected sentiment polarity, VADER compound score, and extracted key phrases.
   - Built-in session rate-limiting and CSRF token verification.

2. **Domain-Augmented NLP Pipeline**
   - **Preprocessing**: Contraction expansion, emoji and URL stripping, whitespace normalization, and strict negation preservation (`not`, `never`, `no`, `neither`, `nor`) for high-precision sentiment calculation.
   - **VADER Sentiment Engine**: Augmented with a calibrated educational domain lexicon (+3.0 to -3.0 pedagogical polarities for terms like *engaging*, *crystal-clear*, *well-paced*, *boring*, *confusing*, *monotonous*, *harsh grading*).
   - **Threshold Calibration**: Configurable and grid-searched compound thresholds maximizing Macro-F1.
   - **Aspect-Level Attribution**: Evaluates sentences independently across 6 pedagogical dimensions:
     - *Teaching Quality*
     - *Course Difficulty*
     - *Syllabus Content*
     - *Learning Experience*
     - *Assessment & Grading*
     - *Facilities/Resources*
   - Contrastive clauses (e.g. *"teaching was great but exams were too hard"*) are cleanly attributed to their respective aspects.
   - **Keyphrase Extraction**: Stopword filtering, lemmatization, and frequency-ranked unigrams/bigrams globally and per faculty/course.
   - **Common Concerns**: Automatically identifies the most frequently criticized aspects and recurring negative bigrams.

3. **Live Real-Time Analytics Dashboard**
   - **KPI Cards**: Total feedback, Positive / Neutral / Negative percentages, Average compound score (-1.0 to +1.0), and Average star rating.
   - **Interactive Charts (Chart.js 4.x)**:
     - *Sentiment Donut*: Overall sentiment split.
     - *Sentiment Trend Over Time*: 90-day time-series line chart with Daily / Weekly toggle.
     - *Aspect Sentiment*: Grouped bar chart comparing Positive, Neutral, and Negative mentions across the 6 educational aspects.
     - *Key Themes*: Horizontal bar chart and tag chips of frequent unigrams.
   - **Real-Time Updates**: Server-Sent Events (SSE) via `/api/stream` with a pulsing green indicator and an automatic 5-second polling fallback.
   - **Faculty Leaderboard & Course Deep Dives**: Dedicated pages ranking professors and curriculum difficulty.
   - **Feedback Explorer**: Searchable, paginated data table with colored sentiment badges and one-click CSV export.

4. **Model Performance Benchmarking**
   - Evaluates baseline VADER vs. domain-augmented VADER vs. tuned VADER vs. a TF-IDF + Logistic Regression reference baseline.
   - Grid search calibrates compound boundaries and records accuracy, precision, recall, F1 (per-class and macro), and confusion matrices in `data/evaluation_report.json`.

---

## Architecture & Tech Stack

- **Backend**: Python 3.10+, Flask (Blueprints & Application Factory pattern)
- **Database**: SQLite with SQLAlchemy ORM (parameterized queries, strictly zero raw SQL string concatenation)
- **NLP**: NLTK VADER, NLTK Tokenizers (`punkt`, `punkt_tab`), Stopwords, WordNet Lemmatizer
- **Machine Learning Baseline**: Scikit-Learn (TF-IDF + Logistic Regression)
- **Frontend**: Semantic HTML5, CSS3 (custom SaaS pastel palette with CSS variables), Vanilla JavaScript, Chart.js 4.x via CDN
- **Real-Time Streaming**: Server-Sent Events (SSE) via `text/event-stream` with subscriber queue management
- **Testing**: pytest

---

## Directory Structure

```
student_feedback_nlp/
├── app/
│   ├── __init__.py            # Flask application factory
│   ├── config.py              # Environment configuration & threshold loader
│   ├── models.py              # SQLAlchemy models (Faculty, Course, Feedback, Admin)
│   ├── routes/
│   │   ├── __init__.py        # Blueprint exports
│   │   ├── api.py             # REST API endpoints & SSE /api/stream
│   │   ├── auth.py            # Admin login & session management
│   │   ├── dashboard.py       # Analytics dashboard & detail views
│   │   ├── feedback.py        # Public submission form & landing page
│   │   └── sse.py             # Thread-safe SSE event broadcaster
│   ├── nlp/
│   │   ├── __init__.py
│   │   ├── aspects.py         # 6 aspect dictionaries & sentence-level sentiment
│   │   ├── domain_lexicon.py  # Education-specific sentiment lexicon
│   │   ├── keywords.py        # Unigram & bigram frequency extraction
│   │   ├── preprocess.py      # Contractions, cleaning, negation preservation
│   │   └── sentiment.py       # Enhanced VADER classifier
│   ├── templates/
│   │   ├── base.html          # Base layout with sidebar & live status badge
│   │   ├── index.html         # Landing hero page with quick CTAs
│   │   ├── submit.html        # Anonymous submission form & thank-you card
│   │   ├── dashboard.html     # Main analytics dashboard & performance table
│   │   ├── faculty.html       # Faculty directory & leaderboard
│   │   ├── faculty_detail.html# Individual faculty analytics
│   │   ├── course.html        # Course catalog
│   │   ├── course_detail.html # Individual course analytics
│   │   ├── feedback_list.html # Searchable, paginated feedback table
│   │   ├── login.html         # Admin login card
│   │   └── 404.html           # Custom 404 error page
│   └── static/
│       ├── css/
│       │   └── style.css      # Custom soft-pastel SaaS stylesheet
│       └── js/
│           ├── app.js         # Character counter, star rating, toasts
│           ├── dashboard.js   # Chart.js initialization & dynamic updates
│           └── live.js        # SSE streaming client & polling fallback
├── data/
│   ├── synthetic_feedback.csv # 2,400 synthetic student comments
│   ├── feedback.db            # SQLite database
│   └── evaluation_report.json # Model benchmark & tuning report
├── scripts/
│   ├── generate_synthetic_data.py # Combinatorial dataset generator
│   ├── seed_db.py                 # SQLite populator with 90-day time spread
│   └── evaluate_model.py          # Grid search & ML comparison benchmark
├── tests/
│   ├── conftest.py            # In-memory test fixtures
│   ├── test_preprocess.py     # Contractions & negation tests
│   ├── test_sentiment.py      # Positive, neutral, negative VADER tests
│   ├── test_aspects.py        # Sentence aspect attribution tests
│   ├── test_validation.py     # 15-1000 char bounds & rating tests
│   └── test_api.py            # REST API & export tests
├── requirements.txt
├── .env.example
├── .env
├── README.md
└── run.py
```

---

## Quickstart & Installation

### 1. Prerequisites
- Python 3.10+ installed
- Git

### 2. Create and Activate Virtual Environment
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Requirements
```bash
pip install -r requirements.txt
```

### 4. Generate Synthetic Data, Seed the Database, and Run Evaluation
Run these three steps in sequence:

```bash
# Step 1: Generate 2,400 realistic student comments across 12 faculty & 10 courses
python scripts/generate_synthetic_data.py

# Step 2: Seed SQLite DB and run items through the NLP pipeline (spread over 90 days)
python scripts/seed_db.py

# Step 3: Run grid-search threshold tuning and generate data/evaluation_report.json
python scripts/evaluate_model.py
```

### 5. Launch Application
```bash
python run.py
```
Open your browser at `http://127.0.0.1:5000`.

---

## Default Admin Credentials

## Admin Login

The application provides a secure admin login page.

Admin credentials are configured locally using environment variables
and are not included in this repository.

---

## Running the Automated Test Suite

Run all unit and integration tests using pytest:

```bash
pytest -v
```

---

## REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/feedback` | Submit student feedback JSON (`{faculty_id, course_id, rating, text}`) |
| `GET` | `/api/stats` | Global or filtered KPI metrics |
| `GET` | `/api/trends` | Time-series sentiment trend data (`interval=daily` or `weekly`) |
| `GET` | `/api/faculty/<id>` | In-depth metrics for an individual professor |
| `GET` | `/api/course/<id>` | In-depth metrics for an individual course |
| `GET` | `/api/keywords` | Frequent unigrams and bigrams |
| `GET` | `/api/aspects` | Aggregated scores across the 6 pedagogical aspects |
| `GET` | `/api/feedback` | Paginated, searchable feedback records |
| `GET` | `/api/export.csv` | Download filtered records as CSV |
| `GET` | `/api/stream` | Server-Sent Events (SSE) live broadcast channel |

---

## Run & Verify Checklist

1. **Homepage (`/`)**:
   - Hero banner with "Give Anonymous Feedback" and "View Admin Dashboard".
   - Quick KPI cards populated from database.
2. **Student Submission (`/submit`)**:
   - Select a faculty and a course.
   - Enter a comment under 15 characters: notice the live counter turns red and submit button is disabled.
   - Enter a realistic comment (e.g., *"The lectures were crystal clear and very engaging, but the midterm exam was hard."*).
   - Click Submit: observe the thank-you card displaying the detected sentiment (`Positive`), the compound score, and the aspect breakdown.
3. **Admin Login (`/login`)**:
   - Enter `admin` / `adminpassword123`.
   - Redirects to `/dashboard`.
4. **Live Dashboard (`/dashboard`)**:
   - Pulsing green **Live** status badge in the top right header.
   - Sentiment Donut chart showing distribution (~40% Pos, ~35% Neg, ~25% Neu).
   - Sentiment Trend chart with Daily/Weekly toggle.
   - 6-dimension Aspect Sentiment chart.
   - Common Concerns section highlighting top criticized aspects and phrases.
   - Model Performance table comparing Baseline VADER, Domain VADER, Tuned VADER, and Logistic Regression.
   - Open `/submit` in a second browser window and submit feedback: observe the dashboard counters and recent activity list update **instantly** without a page refresh!
5. **Leaderboard & Detail Pages (`/faculty`, `/course`)**:
   - Ranked faculty leaderboard. Click "View Analytics" to inspect individual professor insights.
6. **Feedback Explorer (`/feedback-list`)**:
   - Search by keyword or filter by Sentiment.
   - Click "Export Filtered CSV" to download the records.
