import sqlite3
import os
import pandas as pd

DB_PATH = 'database/admissions.db'

def init_db():
    # Ensure database directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute('PRAGMA foreign_keys = ON')

    # Drop tables to re-initialize with enriched data
    cursor.execute('DROP TABLE IF EXISTS predictions')
    cursor.execute('DROP TABLE IF EXISTS students')
    cursor.execute('DROP TABLE IF EXISTS colleges')
    cursor.execute('DROP TABLE IF EXISTS scholarships')
    cursor.execute('DROP TABLE IF EXISTS countries')

    # 1. Colleges Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS colleges (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        country TEXT,
        institute_type TEXT,
        domain TEXT,
        qs_rank INTEGER,
        nirf_rank INTEGER,
        acceptance_rate REAL,
        min_gre INTEGER,
        min_toefl INTEGER,
        min_cgpa REAL,
        tuition_fee_usd INTEGER,
        tuition_fee_inr INTEGER,
        hostel_fee_inr INTEGER,
        living_cost_usd_mo INTEGER,
        website TEXT,
        application_portal TEXT,
        deadline_fall TEXT,
        deadline_spring TEXT
    )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_college_name ON colleges(name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_college_country ON colleges(country)')

    # 2. Students Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        gre_score INTEGER,
        toefl_score INTEGER,
        cgpa REAL,
        sop_strength REAL,
        lor_strength REAL,
        research INTEGER,
        university_rating INTEGER,
        domain TEXT,
        college_name TEXT,
        category TEXT,
        target_country TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 3. Predictions Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        model_used TEXT,
        admission_chance REAL,
        verdict TEXT,
        prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(id)
    )
    ''')

    # 4. Scholarships Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS scholarships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        provider TEXT,
        country TEXT,
        domain TEXT,
        min_eligibility_score REAL,
        value_usd INTEGER,
        value_inr INTEGER,
        coverage TEXT,
        deadline TEXT,
        portal_link TEXT
    )
    ''')

    # 5. Countries Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS countries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        visa_type TEXT,
        visa_fee_usd INTEGER,
        avg_monthly_rent INTEGER,
        avg_monthly_food INTEGER,
        avg_monthly_transport INTEGER,
        avg_monthly_utilities INTEGER,
        local_currency TEXT,
        work_hours_per_week INTEGER,
        pr_pathway TEXT
    )
    ''')

    # Seed Colleges from colleges_master.csv
    if os.path.exists('colleges_master.csv'):
        colleges_df = pd.read_csv('colleges_master.csv')
        for _, row in colleges_df.iterrows():
            cursor.execute('''
                INSERT OR IGNORE INTO colleges 
                (name, country, institute_type, domain, qs_rank, nirf_rank, acceptance_rate, 
                 min_gre, min_toefl, min_cgpa, tuition_fee_usd, tuition_fee_inr, 
                 hostel_fee_inr, living_cost_usd_mo, website) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row['name'], row['country'], row['type'], row['domain'], 
                row['qs_rank_2025'] if pd.notna(row['qs_rank_2025']) else None,
                row['nirf_rank_2024'] if pd.notna(row['nirf_rank_2024']) else None,
                row['acceptance_rate_pct'], row['min_gre'], row['min_toefl'], 
                row['min_cgpa_10scale'], row['tuition_fee_usd_yr'], row['tuition_fee_inr_yr'],
                row['hostel_fee_inr_yr'], row['living_cost_usd_mo'], row['website']
            ))
    
    # Seed Countries from country_living_costs.csv
    if os.path.exists('country_living_costs.csv'):
        countries_df = pd.read_csv('country_living_costs.csv')
        for _, row in countries_df.iterrows():
            cursor.execute('''
                INSERT OR IGNORE INTO countries 
                (name, visa_type, visa_fee_usd, avg_monthly_rent, avg_monthly_food, 
                 avg_monthly_transport, avg_monthly_utilities, local_currency, 
                 work_hours_per_week, pr_pathway) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                row['country'], row['visa_type'], row['visa_fee_usd'], 
                row['avg_rent_usd_mo'], row['avg_food_usd_mo'], 
                row['avg_transport_usd_mo'], row['avg_utilities_usd_mo'], 
                row['currency'], row['work_permit_hrs_pw'], row['pr_pathway']
            ))

    conn.commit()
    conn.close()
    print(f"Database re-initialized with enriched data at {DB_PATH}")

if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        raise SystemExit("Database already exists. Back it up and move it before rebuilding.")
    init_db()
