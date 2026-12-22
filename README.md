# AdmitAI

A college data explorer with SQLite, Flask and an offline regression experiment. The supported standalone workflow fits admission_chance from the provided master_dataset.csv. It does not predict verified real-world admissions outcomes.

## Run the baseline locally

In PowerShell, use a new checkout and Python 3.12.

```powershell
git clone https://github.com/AYUSHPALLAV1/AdmitAI.git
cd AdmitAI
py -m venv .venv
.\.venv\Scripts\python -m pip install numpy pandas
.\.venv\Scripts\python init_db.py
.\.venv\Scripts\python baseline.py
.\.venv\Scripts\python -m unittest test_offline
```

On macOS or Linux use python3 and .venv/bin/python. Initialization creates database/admissions.db. Skip it if the database already exists. Keep GEMINI_API_KEY unset for offline testing.

The training script uses an 80/20 random row split with seed 42, fits scaling on training rows and exports numeric coefficients in models/baseline.json. A local run held out 8,716 rows with mean absolute error 0.0774 on the dataset target. This metric does not establish calibration, generalization to a future admission year or fairness.

## Legacy Flask application

The offline JSON model is separate from the original joblib pipeline. The Flask app needs compatible artifacts from train_models.py, Flask, flask-cors, joblib and scikit-learn. Never load untrusted serialized models. The original prediction query expects an image_url column absent from the clean database. Comparison uses a CGPA heuristic and the displayed R² is a constant. Treat both as placeholders. Avoid using personal records.

Local college lookup works without a Gemini account. Optional enrichment uses google-generativeai and GEMINI_API_KEY and sends the requested college name to the provider. Verify results with the institution.
