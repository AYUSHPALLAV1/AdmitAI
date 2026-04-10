# AdmitAI Project Documentation

## 1) Project Overview

AdmitAI is a full-stack admission intelligence platform that predicts graduate admission probability, helps students explore colleges, compares profiles, and shows scholarship/country context for study planning.

The system combines:
- A Flask backend serving ML-powered APIs.
- A static HTML/CSS/JS frontend for user interaction.
- A SQLite database for colleges, users, and prediction history.
- A data engineering + model training pipeline built with Pandas and scikit-learn.
- Optional Gemini-powered enrichment for dynamic college details.

Core goal:
- Convert a student profile into an actionable admission probability, suggested improvements, and recommended colleges.

---

## 2) High-Level Architecture

```mermaid
flowchart LR
    U[User Browser] --> FE[Frontend HTML/CSS/JS]
    FE -->|REST Calls| API[Flask API app.py]
    API --> ML[Model Bundle .pkl]
    API --> DB[(SQLite admissions.db)]
    API --> AI[Gemini Lookup]
    AI --> DB

    subgraph Data Pipeline
      D1[Raw CSV Sources]
      D2[prepare_master_dataset.py]
      D3[master_dataset.csv]
      D4[train_models.py]
      D5[models/*.pkl]
      D1 --> D2 --> D3 --> D4 --> D5
    end

    D5 --> API
    DB --> FE
```

---

## 3) Repository Structure

- `app.py`  
  Main Flask backend, model loading, API routes, inference logic, DB writes.

- `init_db.py`  
  Rebuilds schema and seeds base college/country data.

- `sync_data.py`  
  Syncs Excel-based images and application links into `colleges` table.

- `prepare_master_dataset.py`  
  Consolidates multiple admission datasets and engineers features.

- `train_models.py`  
  Trains regression models and exports inference artifacts.

- `utils/gemini_lookup.py`  
  Fuzzy local lookup + Gemini enrichment + DB persistence.

- `frontend/`  
  Static UI pages (`index`, `predict`, `colleges`, `compare`, `history`, `scholarships`) and shared JS logic in `frontend/js/app.js`.

- `database/admissions.db`  
  SQLite database used by backend at runtime.

- `models/`  
  Serialized model and preprocessing objects.

- `visualizations.ipynb`  
  Notebook for exploratory plots and feature/model visualization.

---

## 4) Functional Modules

## 4.1 Backend (Flask)

Main capabilities:
- Predict admission chance using model selection (`rf`, `ridge`, `linear`).
- Return matching colleges by domain/country/min CGPA.
- Persist every prediction and user profile to DB.
- Provide analytics/stats and historical predictions.
- Support college details via local DB + AI enrichment.

### API Endpoints

1. `POST /api/predict`
- Input: profile fields like `gre_score`, `toefl_score`, `cgpa`, `sop_strength`, `lor_strength`, `research`, `work_experience`, `university_rating`, `domain`, `category`, `target_country`, `model`.
- Output:
  - `admission_chance`, `percentage`, `verdict`
  - `college_info`, `college_source`
  - `improvement_tips`
  - `matching_colleges`
  - `confidence_band`

2. `GET /api/colleges`
- Optional query: `country`, `domain`
- Output: list from `colleges` table.

3. `POST /api/compare`
- Input: array of profiles.
- Current implementation: simplified/dummy comparison using CGPA ratio.
- Output: ranked list with `admission_chance`, `percentage`, `rank`, `verdict`.

4. `GET /api/history`
- Optional query: `limit` (default 50)
- Output: joined predictions + student metadata.

5. `GET /api/college-details`
- Query: `name`
- Output: local or Gemini-enriched college details.

6. `GET /api/stats`
- Output:
  - `total_predictions`
  - `avg_admission_chance`
  - `model_accuracy_r2` (static value)
  - `total_colleges_in_db`
  - `domain_breakdown`

---

## 4.2 Frontend

Pages:
- `index.html`: Landing page + top-level stats.
- `predict.html`: Full profile form + prediction dashboard + recommendation cards + modal details.
- `colleges.html`: Filterable college catalog.
- `compare.html`: Multi-profile comparison chart.
- `history.html`: Prediction history table.
- `scholarships.html`: Scholarship listing UI (currently static array in page script).

Shared client logic:
- `frontend/js/app.js`
  - `fetchStats()`
  - `submitPrediction()`
  - `renderResult()`
  - `showCollegeDetails()`
  - modal helpers

---

## 5) Database Design

Current table set in `admissions.db`:
- `colleges`
- `students`
- `predictions`
- `scholarships`
- `countries`

Observed data counts:
- colleges: 86
- students: 24
- predictions: 24
- scholarships: 0
- countries: 21

### ER Diagram

```mermaid
erDiagram
    STUDENTS ||--o{ PREDICTIONS : has

    STUDENTS {
        int id PK
        string name
        int gre_score
        int toefl_score
        float cgpa
        float sop_strength
        float lor_strength
        int research
        int university_rating
        string domain
        string college_name
        string category
        string target_country
        datetime created_at
    }

    PREDICTIONS {
        int id PK
        int student_id FK
        string model_used
        float admission_chance
        string verdict
        datetime prediction_date
    }

    COLLEGES {
        int id PK
        string name
        string country
        string institute_type
        string domain
        int qs_rank
        int nirf_rank
        float acceptance_rate
        int min_gre
        int min_toefl
        float min_cgpa
        int tuition_fee_usd
        int tuition_fee_inr
        int hostel_fee_inr
        int living_cost_usd_mo
        string website
        string application_portal
        string deadline_fall
        string deadline_spring
        string image_url
        string ai_description
    }

    SCHOLARSHIPS {
        int id PK
        string name
        string provider
        string country
        string domain
        float min_eligibility_score
        int value_usd
        int value_inr
        string coverage
        string deadline
        string portal_link
    }

    COUNTRIES {
        int id PK
        string name
        string visa_type
        int visa_fee_usd
        int avg_monthly_rent
        int avg_monthly_food
        int avg_monthly_transport
        int avg_monthly_utilities
        string local_currency
        int work_hours_per_week
        string pr_pathway
    }
```

---

## 6) Data Engineering Pipeline

Primary dataset-building workflow:

```mermaid
flowchart TD
    A[nit_combined_clean.csv]
    B[cat_cutoffs_clean.csv]
    C[archive (5)/College_Admission.csv]
    D[admission_prediction_data.csv]
    E[colleges_master.csv]
    F[archive (4)/Data-Table 1.csv]

    A --> P[prepare_master_dataset.py]
    B --> P
    C --> P
    D --> P
    E --> P
    F --> P

    P --> M[master_dataset.csv]
```

Key transformations:
- Converts ranks/cutoffs into proxy CGPA/admission-chance signals.
- Standardizes columns across heterogeneous sources.
- Adds default GRE/TOEFL/SOP/LOR/research/work experience where missing.
- Derives `university_tier` using acceptance-rate and college-category heuristics.
- Encodes category/domain/country:
  - `category_advantage`
  - `domain_enc`
  - `country_enc`

Result:
- `master_dataset.csv` shape: `(43581, 18)`.

---

## 7) Machine Learning System

### 7.1 Features and Target

Training features:
- `cgpa`
- `gre_score`
- `toefl_score`
- `sop_strength`
- `lor_strength`
- `research`
- `work_exp`
- `university_tier`
- `category_advantage`
- `domain_enc`
- `country_enc`
- `year`

Target:
- `admission_chance`

### 7.2 Preprocessing
- Missing values: `SimpleImputer(strategy='median')`
- Scaling: `StandardScaler`
- Train/test split: `test_size=0.2`, `random_state=42`

### 7.3 Trained Models

From training script:
- Linear Regression
- Ridge Regression
- Lasso
- Polynomial (degree 2) + Linear Regression
- Random Forest Regressor
- Gradient Boosting Regressor
- SVR

Exported for runtime use:
- `models/random_forest.pkl`
- `models/ridge_model.pkl`
- `models/linear_model.pkl`
- `models/scaler.pkl`
- `models/imputer.pkl`
- `models/feature_names.pkl`

### 7.4 Inference Flow

```mermaid
sequenceDiagram
    participant User
    participant FE as Frontend
    participant API as Flask /api/predict
    participant ML as Model+Scaler
    participant DB as SQLite
    participant AI as Gemini Lookup

    User->>FE: Submit profile
    FE->>API: POST /api/predict
    API->>API: Build engineered features
    API->>ML: scaler.transform + model.predict
    ML-->>API: admission_chance
    API->>AI: lookup_college(college_name)
    AI-->>API: college details
    API->>DB: Save students + predictions
    API->>DB: Query matching colleges
    API-->>FE: Prediction + recommendations + tips
    FE-->>User: Render charts/cards/modal
```

---

## 8) AI Enrichment Layer

`utils/gemini_lookup.py` behavior:
1. Gets all college names from DB.
2. Uses RapidFuzz fuzzy matching.
3. If local record is missing important fields (`qs_rank` or `ai_description`), calls Gemini.
4. Parses Gemini JSON response.
5. Saves enriched values back to `colleges`.
6. Returns source metadata: `local`, `gemini`, `local+gemini`, or fallback/error.

---

## 9) Visualization Notebook

`visualizations.ipynb` includes:
- Dataset loading
- Data info preview
- Numerical distributions
- Correlation heatmap
- Model score comparison chart
- Random Forest feature importance chart

Note:
- One notebook cell currently has broken multiline string formatting in printed text labels and should be fixed before execution.

---

## 10) Build / Run Instructions

## 10.1 Environment

Recommended Python version:
- Python 3.10+ (project currently runs on Python 3.13 in local environment)

Main Python libraries used:
- flask
- flask-cors
- pandas
- numpy
- scikit-learn
- joblib
- rapidfuzz
- google-generativeai
- openpyxl (for Excel sync via pandas)
- matplotlib
- seaborn

## 10.2 Database Initialization

```bash
python init_db.py
```

Optional enrichment sync:

```bash
python sync_data.py
```

## 10.3 Train Models

```bash
python prepare_master_dataset.py
python train_models.py
```

## 10.4 Start Backend

```bash
python app.py
```

Backend URL:
- `http://localhost:5000`

## 10.5 Start Frontend

Serve static files from `frontend/`:

```bash
cd frontend
python -m http.server 8000
```

Frontend URL:
- `http://localhost:8000`

---

## 11) Current Strengths

- End-to-end ML product flow from raw datasets to inference API.
- Practical feature engineering from multiple heterogeneous admissions sources.
- Persisted prediction history for longitudinal analysis.
- College recommendation and AI-powered detail enrichment in user flow.
- Multi-page frontend covering major student decision workflows.

---

## 12) Known Gaps and Risks

- API key handling:
  - Gemini key is hardcoded fallback in code and should be removed from source and loaded only from environment variables.
- `/api/compare`:
  - Uses placeholder CGPA-based logic, not trained model inference.
- Scholarships:
  - Frontend scholarships are static and not sourced from DB/API yet.
- `/api/stats`:
  - `model_accuracy_r2` is static, not dynamically computed from actual evaluation artifacts.
- Frontend inconsistency:
  - Some UI fields expect `tuition_fee_usd_yr` while DB/API provides `tuition_fee_usd`.
- Visual notebook:
  - Contains one malformed cell string block needing cleanup.

---

## 13) Suggested Next Enhancements

1. Security hardening:
- Remove hardcoded secrets.
- Add `.env` pattern and environment validation.

2. ML robustness:
- Add model registry/metadata JSON with evaluation metrics and training date.
- Implement calibrated confidence intervals.

3. API improvements:
- Add schema validation for request payloads.
- Add pagination for `colleges` and `history`.
- Add dedicated `/api/scholarships` endpoint and DB-backed search filters.

4. Frontend quality:
- Centralize API response mapping.
- Add empty/error/loading states consistently.

5. MLOps/reproducibility:
- Add dependency lock file and reproducible setup script.
- Add automated tests for API routes and data transforms.

---

## 14) Quick Reference

- App entry: `app.py`
- DB setup: `init_db.py`
- Data sync: `sync_data.py`
- Dataset prep: `prepare_master_dataset.py`
- Model training: `train_models.py`
- AI enrichment: `utils/gemini_lookup.py`
- Frontend entry: `frontend/index.html`
- Analysis notebook: `visualizations.ipynb`

