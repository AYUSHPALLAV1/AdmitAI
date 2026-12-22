from flask import Flask, request, jsonify
from flask_cors import CORS
from baseline import score, PATH
import numpy as np
import pandas as pd
import sqlite3
import os
from datetime import datetime
from utils.gemini_lookup import lookup_college

app = Flask(__name__)
CORS(app, origins=["http://localhost:8000", "http://127.0.0.1:8000"])

DB_PATH = 'database/admissions.db'

# Load legacy model files only after explicitly opting in to trusted artifacts.
# Helper: Domain Mapping
DOMAIN_MAP = {'Engineering': 1, 'Medical': 2, 'Management': 3, 'Science': 4, 'Law': 5, 'Architecture': 6, 'Arts': 7, 'Agriculture': 8, 'Pharmacy': 9}
# Helper: Category Advantage Mapping
CAT_ADV = {'OPEN': 0, 'OBC-NCL': 0.3, 'EWS': 0.35, 'SC': 0.5, 'ST': 0.6, 'GENERAL': 0}
# Helper: Country Mapping
COUNTRY_MAP = {'India': 1, 'USA': 2, 'Canada': 3, 'UK': 4, 'Australia': 5, 'Germany': 6, 'Singapore': 7}

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.get_json()
    
    # 1. Extract and Clean Inputs
    try:
        gre = int(data.get('gre_score', 0))
        toefl = int(data.get('toefl_score', 0))
        cgpa = float(data.get('cgpa', 0))
        sop = float(data.get('sop_strength', 3.0))
        lor = float(data.get('lor_strength', 3.0))
        research = int(data.get('research', 0))
        work_exp = float(data.get('work_experience', 0))
        univ_rating = int(data.get('university_rating', 3))
        domain = data.get('domain', 'Engineering')
        college_name = data.get('college_name', '')
        category = data.get('category', 'OPEN').upper()
        target_country = data.get('target_country', 'India')
        model_type = data.get('model', 'rf').lower()
        
        # Derived features
        domain_enc = DOMAIN_MAP.get(domain, 1)
        cat_adv = CAT_ADV.get(category, 0)
        country_enc = COUNTRY_MAP.get(target_country, 0)
        year = datetime.now().year
        
        # Feature vector for prediction
        # FEATURES = ['cgpa', 'gre_score', 'toefl_score', 'sop_strength', 'lor_strength', 'research', 'work_exp', 'university_tier', 'category_advantage', 'domain_enc', 'country_enc', 'year']
        university_tier = univ_rating 
        
        features = [cgpa, gre, toefl, sop, lor, research, work_exp, university_tier, cat_adv, domain_enc, country_enc, year]
        if os.getenv("ADMITAI_TRUST_LOCAL_MODELS") == "1" and model_type in {"rf", "ridge", "linear"}:
            import joblib
            filenames = {"rf": "random_forest", "ridge": "ridge_model", "linear": "linear_model"}
            scaler = joblib.load("models/scaler.pkl")
            model = joblib.load("models/" + filenames[model_type] + ".pkl")
            prediction = float(np.clip(model.predict(scaler.transform([features]))[0], 0, 1))
        else:
            if not PATH.exists():
                return jsonify(error="Run python baseline.py first"), 503
            model_type = "ridge-baseline"
            prediction = score(features)

        # 3. Verdict Logic
        verdict = "Low"
        if prediction >= 0.75: verdict = "High"
        elif prediction >= 0.50: verdict = "Medium"
        
        # 4. College Info Lookup (Local + Gemini)
        college_res = lookup_college(college_name) if college_name else {"source": "none", "data": {}}
        
        # 5. Find matching colleges from DB
        conn = get_db_connection()
        # Find colleges in same domain and country (or globally)
        match_query = '''
            SELECT name, country, domain, qs_rank, tuition_fee_usd, application_portal, website, NULL AS image_url 
            FROM colleges 
            WHERE (domain = ? OR domain IS NULL)
            AND (country = ? OR country IS NULL)
            AND (min_cgpa <= ? OR min_cgpa IS NULL)
            LIMIT 5
        '''
        matching_colleges_raw = conn.execute(match_query, (domain, target_country, cgpa)).fetchall()
        matching_colleges = [dict(c) for c in matching_colleges_raw]
        
        # 6. Save to Database
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO students (name, gre_score, toefl_score, cgpa, sop_strength, lor_strength, research, university_rating, domain, college_name, category, target_country)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Student', gre, toefl, cgpa, sop, lor, research, univ_rating, domain, college_name, category, target_country))
        student_id = cur.lastrowid
        
        cur.execute('''
            INSERT INTO predictions (student_id, model_used, admission_chance, verdict)
            VALUES (?, ?, ?, ?)
        ''', (student_id, model_type, float(prediction), verdict))
        conn.commit()
        conn.close()
        
        # 6. Response Construction
        response = {
            'admission_chance': float(prediction),
            'percentage': float(prediction * 100),
            'verdict': verdict,
            'model_used': model_type,
            'college_source': college_res['source'],
            'college_info': college_res['data'],
            'improvement_tips': [
                "Focus on increasing CGPA to above 9.0" if cgpa < 9.0 else "CGPA is strong",
                "Try to get a GRE score above 320" if gre < 320 else "GRE score is competitive",
                "Engage in more research projects" if research == 0 else "Research experience is a plus"
            ],
            'matching_colleges': matching_colleges,
            'confidence_band': None
        }
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/colleges', methods=['GET'])
def get_colleges():
    country = request.args.get('country')
    domain = request.args.get('domain')
    
    conn = get_db_connection()
    query = 'SELECT * FROM colleges WHERE 1=1'
    params = []
    
    if country:
        query += ' AND country = ?'
        params.append(country)
    if domain:
        query += ' AND domain = ?'
        params.append(domain)
        
    colleges = conn.execute(query, params).fetchall()
    conn.close()
    
    return jsonify([dict(c) for c in colleges])

@app.route('/api/compare', methods=['POST'])
def compare():
    from html import escape
    data = request.get_json()
    if not isinstance(data, list) or not 1 <= len(data) <= 20:
        return jsonify(error="Provide 1 to 20 profiles"), 400
    if not PATH.exists():
        return jsonify(error="Run python baseline.py first"), 503
    results = []
    for i, profile in enumerate(data):
        try:
            if not isinstance(profile, dict):
                raise ValueError
            chance = score([float(profile["cgpa"]), 0, 0, 3, 3, 0, 0, 3, 0, 1, 1, datetime.now().year])
        except (ValueError, TypeError, KeyError):
            return jsonify(error="Invalid CGPA"), 400
        verdict = "High" if chance > 0.75 else "Medium" if chance > 0.5 else "Low"
        results.append({
            'name': escape(str(profile.get('name', f'Student {i+1}'))[:100]),
            'admission_chance': chance,
            'percentage': chance * 100,
            'verdict': verdict
        })
    
    # Rank them
    results.sort(key=lambda x: x['admission_chance'], reverse=True)
    for i, r in enumerate(results):
        r['rank'] = i + 1
        
    return jsonify(results)

@app.route('/api/history', methods=['GET'])
def get_history():
    limit = request.args.get('limit', 50)
    conn = get_db_connection()
    history = conn.execute('''
        SELECT p.*, s.domain, s.target_country, s.college_name
        FROM predictions p
        JOIN students s ON p.student_id = s.id
        ORDER BY prediction_date DESC
        LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return jsonify([dict(h) for h in history])

@app.route('/api/college-details', methods=['GET'])
def college_details():
    name = request.args.get('name')
    if not name:
        return jsonify({'error': 'College name is required'}), 400
    
    try:
        # Use existing lookup_college which uses local + Gemini
        res = lookup_college(name)
        return jsonify(res)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db_connection()
    total_preds = conn.execute('SELECT COUNT(*) FROM predictions').fetchone()[0]
    avg_chance = conn.execute('SELECT AVG(admission_chance) FROM predictions').fetchone()[0] or 0
    total_colleges = conn.execute('SELECT COUNT(*) FROM colleges').fetchone()[0]
    
    domain_counts = conn.execute('''
        SELECT s.domain, COUNT(*) as count 
        FROM predictions p 
        JOIN students s ON p.student_id = s.id 
        GROUP BY s.domain
    ''').fetchall()
    
    conn.close()
    
    return jsonify({
        'total_predictions': total_preds,
        'avg_admission_chance': float(avg_chance),
        'model_accuracy_r2': None,
        'total_colleges_in_db': total_colleges,
        'gemini_lookups_today': None,
        'domain_breakdown': {row['domain']: row['count'] for row in domain_counts}
    })

if __name__ == '__main__':
    app.run(port=5000, debug=False)
