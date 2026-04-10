# AdmitAI Project Report

## Title
AdmitAI: An ML-Driven Admission Intelligence and University Recommendation System

## 1. Abstract
AdmitAI is a full-stack decision-support platform designed to estimate student admission probability and provide university recommendation insights. The system integrates data engineering, machine learning regression models, a Flask REST backend, and a static web frontend. It uses historical admissions datasets, feature engineering, and model inference to generate admission chance scores, recommendation tips, and matching colleges. The platform also supports AI-based college profile enrichment and stores user prediction history for analytics. This report presents the problem, system design, implementation, model pipeline, database schema, results, limitations, and future enhancement roadmap.

## 2. Introduction
Graduate admission planning often requires students to combine many factors such as CGPA, GRE/TOEFL, profile strength, and university expectations. Most students do not have a unified tool for prediction, comparison, and institutional exploration.

AdmitAI addresses this gap by providing:
- Admission probability prediction
- College shortlisting support
- Profile comparison
- Historical prediction tracking
- Country and scholarship context

## 3. Problem Statement
Students need a practical, data-driven platform that can:
- Predict likelihood of admission based on profile inputs
- Suggest better-fit colleges
- Provide quick actionable improvements
- Store and analyze prediction outcomes

## 4. Objectives
- Build a robust data pipeline from multiple admissions sources
- Train and deploy regression models for admission chance prediction
- Develop APIs for prediction, history, and college discovery
- Deliver a user-friendly frontend for interactive usage
- Persist student and prediction records in a relational database

## 5. Scope
In scope:
- End-to-end ML workflow (data preparation to inference)
- Backend API development and integration with frontend
- SQLite-based operational storage
- Visualization notebook for exploratory analysis

Out of scope:
- Production-grade deployment hardening
- Full scholarship API integration
- Continuous retraining pipeline automation

## 6. System Architecture

```mermaid
flowchart LR
    U[User] --> FE[Frontend: HTML/CSS/JS]
    FE -->|HTTP REST| BE[Flask Backend]
    BE --> DB[(SQLite admissions.db)]
    BE --> ML[Trained Models + Scaler]
    BE --> AI[Gemini Enrichment]
    AI --> DB

    subgraph Offline ML Pipeline
    R1[Raw CSV Datasets] --> P[prepare_master_dataset.py]
    P --> M[master_dataset.csv]
    M --> T[train_models.py]
    T --> A[models/*.pkl]
    end

    A --> BE
```

## 7. Technology Stack
- Backend: Flask, Flask-CORS
- Data & ML: Pandas, NumPy, scikit-learn, joblib
- Database: SQLite
- Frontend: HTML, CSS, JavaScript, Chart.js, AOS
- AI Enrichment: Google Gemini API + RapidFuzz
- Analysis: Jupyter Notebook, Matplotlib, Seaborn

## 8. Data Sources and Preparation
Primary datasets merged into the training master:
- `nit_combined_clean.csv`
- `cat_cutoffs_clean.csv`
- `archive (5)/College_Admission.csv`
- `admission_prediction_data.csv`
- `colleges_master.csv`
- `archive (4)/Data-Table 1.csv`

Pipeline highlights:
- Standardized schema across heterogeneous sources
- Generated proxy admission chance where needed
- Added default values for unavailable profile columns
- Engineered encoded features:
  - `category_advantage`
  - `domain_enc`
  - `country_enc`
- Enhanced `university_tier` using college categories and acceptance-rate heuristics

Resulting master dataset:
- `master_dataset.csv`: 43,581 rows × 18 columns

## 9. Machine Learning Methodology

### 9.1 Target Variable
- `admission_chance` (continuous value from 0 to 1)

### 9.2 Input Features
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

### 9.3 Preprocessing
- Missing-value handling: median imputation
- Feature normalization: standard scaling
- Data split: train-test split (80:20)

### 9.4 Trained Models
- Linear Regression
- Ridge Regression
- Lasso Regression
- Polynomial Regression (degree 2)
- Random Forest Regressor
- Gradient Boosting Regressor
- Support Vector Regressor

Runtime exported artifacts:
- `models/random_forest.pkl`
- `models/ridge_model.pkl`
- `models/linear_model.pkl`
- `models/scaler.pkl`
- `models/imputer.pkl`
- `models/feature_names.pkl`

## 10. Backend API Design

Implemented core APIs:
- `POST /api/predict`: predicts admission chance and returns recommendations
- `GET /api/colleges`: filters colleges by domain/country
- `POST /api/compare`: compares multiple profiles (current simplified logic)
- `GET /api/history`: returns historical predictions
- `GET /api/college-details`: fetches local/Gemini-enriched college profile
- `GET /api/stats`: platform-level metrics

Prediction workflow:

```mermaid
sequenceDiagram
    participant User
    participant FE as Frontend
    participant API as Flask API
    participant ML as Model Layer
    participant DB as SQLite

    User->>FE: Submit profile form
    FE->>API: POST /api/predict
    API->>ML: Transform features + infer
    ML-->>API: admission_chance
    API->>DB: Insert student + prediction
    API->>DB: Query matching colleges
    API-->>FE: chance + verdict + tips + colleges
```

## 11. Database Design
Tables:
- `students`
- `predictions`
- `colleges`
- `scholarships`
- `countries`

Observed current counts:
- colleges: 86
- students: 24
- predictions: 24
- scholarships: 0
- countries: 21

Entity relationship:

```mermaid
erDiagram
    STUDENTS ||--o{ PREDICTIONS : generates
```

## 12. Frontend Modules
- `index.html`: landing and statistics
- `predict.html`: admission form and detailed prediction result visualization
- `colleges.html`: college catalog and filters
- `compare.html`: multi-student profile comparison chart
- `history.html`: historical prediction table
- `scholarships.html`: scholarship cards (currently static list)
- Shared script: `frontend/js/app.js`

## 13. Results and Deliverables
Delivered components:
- Complete full-stack working prototype
- Trained model artifacts for runtime inference
- SQLite schema and seed scripts
- Data synchronization utility from Excel to DB
- Visualization notebook (`visualizations.ipynb`)
- Technical documentation (`PROJECT_DOCUMENTATION.md`)

## 14. Limitations
- Gemini API key fallback is present in source and should be environment-only
- `/api/compare` uses simplified CGPA-based logic instead of ML inference
- Scholarships are not yet DB/API-driven in frontend
- Some field naming mismatches exist between UI and DB response fields
- Notebook contains a malformed print cell that needs cleanup before full run

## 15. Future Work
- Secure secret management via environment configuration only
- Implement schema-level validation for API payloads
- Add `/api/scholarships` and full database-backed scholarship flow
- Upgrade compare endpoint to model-based scoring
- Add pagination, filtering, and robust error states
- Add test suite and reproducible dependency lock setup

## 16. Conclusion
AdmitAI demonstrates a practical application of machine learning for education analytics by combining predictive modeling, recommendation logic, and a user-centric web interface. The project successfully builds an end-to-end pipeline from raw admission datasets to live profile scoring. With security hardening and API refinements, the platform can evolve into a robust academic decision-assistance product.

## 17. File References
- `app.py`
- `init_db.py`
- `prepare_master_dataset.py`
- `train_models.py`
- `sync_data.py`
- `utils/gemini_lookup.py`
- `frontend/js/app.js`
- `visualizations.ipynb`
