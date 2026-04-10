import pandas as pd
import numpy as np
import os

# 1. Load primary datasets
nit = pd.read_csv('nit_combined_clean.csv')
cat = pd.read_csv('cat_cutoffs_clean.csv')
kaggle_grad = pd.read_csv('archive (5)/College_Admission.csv')
admission_pred = pd.read_csv('admission_prediction_data.csv')
colleges_master = pd.read_csv('colleges_master.csv')
archive_4 = pd.read_csv('archive (4)/Data-Table 1.csv')

# Precompute acceptance rates from archive_4
archive_4['acceptance_rate'] = archive_4['Admissions total'] / archive_4['Applicants total']
archive_4_mapping = dict(zip(archive_4['Name'].str.lower(), archive_4['acceptance_rate']))

# 2. Preprocess NIT
def rank_to_cgpa(rank):
    if pd.isna(rank): return np.nan
    if rank < 1000:   return 9.5
    if rank < 5000:   return 9.0
    if rank < 15000:  return 8.5
    if rank < 25000:  return 8.0
    if rank < 50000:  return 7.5
    return 7.0

nit['cgpa'] = nit['closing_rank'].apply(rank_to_cgpa)
nit['admission_chance'] = 1 - (nit['closing_rank'] / nit['closing_rank'].max())
nit['domain'] = 'Engineering'
nit_final = nit[['institute', 'branch', 'category_clean', 'cgpa', 'year', 'admission_chance', 'domain']].copy()
nit_final.columns = ['institute', 'branch', 'category', 'cgpa', 'year', 'admission_chance', 'domain']
nit_final['target_country'] = 'India'

# 3. Preprocess CAT
cat['admission_chance'] = cat['cat_pct_general'] / 100
cat['cgpa'] = 8.5
cat['domain'] = 'Management'
cat['category'] = 'OPEN'
cat_final = cat[['institute', 'program', 'category', 'cgpa', 'year', 'admission_chance', 'domain']].copy()
cat_final.columns = ['institute', 'branch', 'category', 'cgpa', 'year', 'admission_chance', 'domain']
cat_final['target_country'] = 'India'

# 4. Preprocess Kaggle Graduate (archive 5)
kaggle_grad.columns = kaggle_grad.columns.str.strip().str.lower().str.replace(' ', '_')
kaggle_grad['cgpa'] = kaggle_grad['board_percentage'] / 10
kaggle_grad['admission_chance'] = kaggle_grad['admission_probability']
kaggle_grad['domain'] = kaggle_grad['preferred_stream']
kaggle_grad['institute'] = 'Kaggle University'
kaggle_grad['branch'] = kaggle_grad['preferred_stream']
kaggle_grad['year'] = 2024
kaggle_grad['target_country'] = 'USA' # Default for this dataset
kaggle_final = kaggle_grad[['institute', 'branch', 'category', 'cgpa', 'year', 'admission_chance', 'domain', 'target_country']].copy()

# 5. Preprocess admission_prediction_data.csv
admission_pred = admission_pred.rename(columns={
    'cgpa_10scale': 'cgpa',
    'research_experience': 'research',
    'work_experience_yrs': 'work_exp',
    'university_rating': 'university_tier'
})
# Fill missing features with defaults
admission_pred['gre_score'] = admission_pred['gre_score'].fillna(0)
admission_pred['toefl_score'] = admission_pred['toefl_score'].fillna(0)
admission_pred['sop_strength'] = admission_pred['sop_strength'].fillna(3.0)
admission_pred['lor_strength'] = admission_pred['lor_strength'].fillna(3.0)
admission_pred['research'] = admission_pred['research'].fillna(0)
admission_pred['work_exp'] = admission_pred['work_exp'].fillna(0)
admission_pred['year'] = 2024
admission_pred['branch'] = 'General'
admission_pred['institute'] = 'Global University' # Placeholder

pred_final = admission_pred[['institute', 'branch', 'category', 'cgpa', 'year', 'admission_chance', 'domain', 'target_country', 
                             'gre_score', 'toefl_score', 'sop_strength', 'lor_strength', 'research', 'work_exp', 'university_tier']].copy()

# 6. Combine all sources
# Add missing columns to nit, cat, kaggle for consistent concat
for df in [nit_final, cat_final, kaggle_final]:
    df['gre_score'] = 0
    df['toefl_score'] = 0
    df['sop_strength'] = 3.0
    df['lor_strength'] = 3.0
    df['research'] = 0
    df['work_exp'] = 0
    df['university_tier'] = 2 # Default

master = pd.concat([nit_final, cat_final, kaggle_final, pred_final], ignore_index=True)

# 7. Advanced Feature Engineering
# University Tier enrichment from colleges_master
tier_mapping = dict(zip(colleges_master['name'].str.lower(), colleges_master['category']))

def get_enhanced_tier(row):
    inst = str(row['institute']).lower()
    
    # 1. Check archive_4 for acceptance rate
    for name, rate in archive_4_mapping.items():
        if name in inst:
            if rate < 0.1: return 5
            if rate < 0.25: return 4
            if rate < 0.5: return 3
            if rate < 0.75: return 2
            return 1
            
    # 2. Check colleges_master mapping
    for name, cat_str in tier_mapping.items():
        if name in inst:
            if 'Top-Tier' in cat_str or 'IIT' in cat_str: return 5
            if 'Tier-1' in cat_str or 'IIM' in cat_str or 'NIT' in cat_str: return 4
            if 'Tier-2' in cat_str: return 3
            if 'Tier-3' in cat_str: return 2
    return row['university_tier'] # Fallback

master['university_tier'] = master.apply(get_enhanced_tier, axis=1)

# Category advantage
cat_adv_map = {'OPEN': 0, 'OBC-NCL': 0.3, 'EWS': 0.35, 'SC': 0.5, 'ST': 0.6, 
               'general': 0, 'obc': 0.3, 'sc': 0.5, 'st': 0.6, 'ews': 0.35, 'General': 0}
master['category_advantage'] = master['category'].astype(str).str.lower().map({k.lower(): v for k, v in cat_adv_map.items()}).fillna(0)

# Domain Encoding
domain_map = {'Engineering': 1, 'Medical': 2, 'Management': 3, 'Science': 4, 'Law': 5, 'Architecture': 6, 'Arts': 7, 'Agriculture': 8, 'Pharmacy': 9}
master['domain_enc'] = master['domain'].map(domain_map).fillna(1)

# Country Encoding (Optional, but useful)
country_map = {'India': 1, 'USA': 2, 'Canada': 3, 'UK': 4, 'Australia': 5, 'Germany': 6, 'Singapore': 7}
master['country_enc'] = master['target_country'].map(country_map).fillna(0)

# 8. Export Master Dataset
master.to_csv('master_dataset.csv', index=False)
print('Master dataset shape:', master.shape)
print('Columns:', master.columns.tolist())
