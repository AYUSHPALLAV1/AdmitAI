# AdmitAI

A college data explorer with SQLite, Flask and an offline regression experiment. The supported standalone workflow fits admission_chance from the provided master_dataset.csv. It does not predict verified real-world admissions outcomes.

## Run the baseline locally

In PowerShell, use a new checkout and Python 3.12.

```powershell
git clone https://github.com/AYUSHPALLAV1/AdmitAI.git
cd AdmitAI
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-local.txt
.\.venv\Scripts\python init_db.py
.\.venv\Scripts\python baseline.py
.\.venv\Scripts\python -m unittest test_offline test_local_flow
```

On macOS or Linux use python3 and .venv/bin/python. Initialization creates database/admissions.db. Skip it if the database already exists. Keep GEMINI_API_KEY unset for offline testing.

The training script uses an 80/20 random row split with seed 42, fits scaling on training rows and exports numeric coefficients in models/baseline.json. A local run held out 8,716 rows with mean absolute error 0.0774 on the dataset target. This metric does not establish calibration, generalization to a future admission year or fairness.

## Run the API and website

After the setup above, run `.\.venv\Scripts\python app.py`. In another terminal from the same directory, run `python -m http.server 8000 --bind 127.0.0.1 --directory frontend`. Visit http://127.0.0.1:8000/ and check http://127.0.0.1:5000/api/stats. Use synthetic data since predictions are saved locally. Stop both processes with Ctrl+C.

By default predictions use the JSON ridge model regardless of the legacy selector. Check model_used in the API response. Comparison varies CGPA and holds other fields at defaults. Missing evaluation statistics return null. Only enable ADMITAI_TRUST_LOCAL_MODELS=1 with your own trusted joblib artifacts, joblib and a matching scikit-learn environment.

Local college lookup works without a Gemini account. Optional enrichment uses google-generativeai and GEMINI_API_KEY and sends the requested college name to the provider. Verify results with the institution.

## Generalization checks

After installing the local requirements, run `python evaluate_ridge.py`. The script compares ridge to the training-set target mean. It fits scaling and model parameters on training rows only. For grouping, it uses the model inputs excluding year. Identical observed profiles cannot cross the split. This is not proof of person-level separation.

| Holdout | Train | Test | Ridge MAE | Ridge RMSE | Mean baseline MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grouped predictors | 35,802 | 7,779 | 0.08759 | 0.13100 | 0.25795 |
| 2025 profiles excluded from earlier years' training | 43,561 | 20 | 0.24035 | 0.27572 | 0.35306 |

The 2025 test is too small for a stable estimate. Its much larger error warrants a larger time-based validation before any real-world use. These are errors against the supplied target column, not an assessment of whether applicants were admitted.

[Reproducible evaluation run](https://github.com/AYUSHPALLAV1/AdmitAI/actions/runs/51141111657)
