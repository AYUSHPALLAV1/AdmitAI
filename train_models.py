import pandas as pd
import numpy as np
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

# 1. Load the enriched master dataset
df = pd.read_csv('master_dataset.csv')
print('Enriched Master Dataset Shape:', df.shape)

# 2. Define Features and Target
FEATURES = ['cgpa', 'gre_score', 'toefl_score', 'sop_strength', 
            'lor_strength', 'research', 'work_exp', 'university_tier', 
            'category_advantage', 'domain_enc', 'country_enc', 'year']
TARGET = 'admission_chance'

# 3. Preprocessing
imputer = SimpleImputer(strategy='median')
X = pd.DataFrame(imputer.fit_transform(df[FEATURES]), columns=FEATURES)
y = df[TARGET].fillna(df[TARGET].median())

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

scaler = StandardScaler()
X_tr = scaler.fit_transform(X_train)
X_te = scaler.transform(X_test)

# 4. Training Models
models = {
    'Linear': LinearRegression(),
    'Ridge': Ridge(alpha=1.0),
    'Lasso': Lasso(alpha=0.01),
    'Poly2': Pipeline([('p', PolynomialFeatures(2)), ('l', LinearRegression())]),
    'RF': RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
    'GBR': GradientBoostingRegressor(n_estimators=100, random_state=42),
    'SVR': SVR(kernel='rbf', C=10, epsilon=0.05),
}

results = {}
for name, m in models.items():
    print(f"Training {name}...")
    m.fit(X_tr, y_train)
    p = np.clip(m.predict(X_te), 0, 1)
    results[name] = {
        'R2': round(r2_score(y_test, p), 4),
        'MAE': round(mean_absolute_error(y_test, p), 4),
        'RMSE': round(np.sqrt(mean_squared_error(y_test, p)), 4)
    }

# 5. Display Results
res_df = pd.DataFrame(results).T.sort_values('R2', ascending=False)
print("\nEnriched Model Performance:")
print(res_df)

# 6. Export Models
os.makedirs('models', exist_ok=True)
joblib.dump(models['RF'], 'models/random_forest.pkl')
joblib.dump(models['Ridge'], 'models/ridge_model.pkl')
joblib.dump(models['Linear'], 'models/linear_model.pkl')
joblib.dump(scaler, 'models/scaler.pkl')
joblib.dump(imputer, 'models/imputer.pkl')
joblib.dump(FEATURES, 'models/feature_names.pkl')

print('\nAll enriched models and preprocessing objects exported to models/ directory.')
