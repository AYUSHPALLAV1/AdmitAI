import json, sqlite3, re, os
from difflib import get_close_matches

# Note: API key should be set in environment or provided during initialization
API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
gemini = None
if API_KEY:
    import google.generativeai as genai
    genai.configure(api_key=API_KEY)
    gemini = genai.GenerativeModel('gemini-flash-latest')

DB_PATH = 'database/admissions.db'
MATCH_THRESHOLD = 85

def get_all_college_names():
    try:
        conn = sqlite3.connect(DB_PATH)
        names = [r[0] for r in conn.execute('SELECT name FROM colleges').fetchall()]
        conn.close()
        return names
    except Exception as e:
        print(f"Error fetching names: {e}")
        return []

def find_college_local(query: str):
    names = get_all_college_names()
    if not names: return None
    
    # Fuzzy matching
    matches = get_close_matches(query.casefold(), [x.casefold() for x in names], n=1, cutoff=MATCH_THRESHOLD/100)
    if matches:
        match = next(n for n in names if n.casefold() == matches[0])
        if match:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row # To get dictionary-like rows
            row = conn.execute(
                'SELECT * FROM colleges WHERE name=?', (match,)
            ).fetchone()
            conn.close()
            return dict(row) if row else None
    return None

PROMPT_TEMPLATE = '''
You are an expert academic counselor. For the university "{college}", 
provide the most accurate and up-to-date information.
Return ONLY a valid JSON object with these exact keys:
  "name": "Full name of the university",
  "country": "Country where it is located",
  "domain": "Main field of study (e.g., Engineering, Medical, Management)",
  "acceptance_rate_pct": float (0-100 percentage),
  "min_gre": integer (minimum GRE score),
  "min_toefl": integer (minimum TOEFL score),
  "min_cgpa_10scale": float (minimum CGPA on a 10.0 scale),
  "tuition_fee_usd_yr": integer (approx annual tuition in USD),
  "tuition_fee_inr_yr": integer (approx annual tuition in INR),
  "living_cost_usd_mo": integer (approx monthly living cost in USD),
  "entrance_exam": "Required entrance exams",
  "qs_rank": integer (Global QS Rank),
  "nirf_rank": integer (Indian NIRF Rank if applicable),
  "top_programs": ["List of up to 4 major programs"],
  "website": "Official website URL",
  "application_portal": "Official application link",
  "ai_description": "A compelling 100-word summary of the university's reputation, campus, and key strengths."

CRITICAL: Return ONLY the JSON object. If you don't know a value, use null.
Do NOT invent information. If the university does not exist or you cannot find details, 
return all values as null except for the name.
'''

def fetch_from_gemini(college_name: str) -> dict:
    if gemini is None:
        return {"error": "College enrichment unavailable", "name": college_name}
    try:
        print(f"Calling Gemini for: {college_name}")
        prompt = PROMPT_TEMPLATE.format(college=college_name)
        response = gemini.generate_content(prompt)
        raw = response.text.strip()
        
        # Strip potential markdown backticks
        raw = re.sub(r'```(?:json)?', '', raw).strip('` \n')
        
        # Find JSON boundaries
        start = raw.find('{')
        end = raw.rfind('}') + 1
        if start != -1 and end != 0:
            raw = raw[start:end]
            
        data = json.loads(raw)
        print(f"Gemini successfully fetched data for: {data.get('name')}")
        return data
    except Exception as e:
        print(f"Gemini API Error for '{college_name}': {e}")
        return {"error": str(e), "name": college_name}

def save_to_db(data: dict):
    try:
        conn = sqlite3.connect(DB_PATH)
        # Ensure description column exists
        try:
            conn.execute("ALTER TABLE colleges ADD COLUMN ai_description TEXT")
        except sqlite3.OperationalError:
            pass 

        conn.execute('''
            INSERT OR REPLACE INTO colleges 
            (name, country, domain, acceptance_rate, min_gre, 
             min_toefl, min_cgpa, tuition_fee_usd, tuition_fee_inr, 
             living_cost_usd_mo, qs_rank, nirf_rank, website, application_portal, ai_description) 
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', 
            (data.get('name'), data.get('country'), 
             data.get('domain'), data.get('acceptance_rate_pct'), 
             data.get('min_gre'), data.get('min_toefl'), 
             data.get('min_cgpa_10scale'), 
             data.get('tuition_fee_usd_yr'), 
             data.get('tuition_fee_inr_yr'), 
             data.get('living_cost_usd_mo'), 
             data.get('qs_rank'), data.get('nirf_rank'),
             data.get('website'), data.get('application_portal'),
             data.get('ai_description')))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error saving to DB: {e}")

def lookup_college(name: str) -> dict:
    # 1. Try local DB first
    local = find_college_local(name)
    
    # 2. Check completeness (missing rank or description means we need Gemini)
    is_incomplete = not local or not local.get('qs_rank') or not local.get('ai_description')
    
    if is_incomplete:
        print(f"Local record for '{name}' is missing details. Querying Gemini...")
        gemini_data = fetch_from_gemini(name)
        
        if "error" not in gemini_data:
            # Merge: Use local for established URLs, Gemini for dynamic stats
            if local:
                merged = {**local, **gemini_data}
                save_to_db(merged)
                return {'source': 'local+gemini', 'data': merged}
            else:
                save_to_db(gemini_data)
                return {'source': 'gemini', 'data': gemini_data}
        else:
            # If Gemini fails, return whatever local we have (or an error if none)
            if local:
                return {'source': 'local (fallback)', 'data': local}
            return {'source': 'error', 'data': gemini_data}
    
    return {'source': 'local', 'data': local}
