import pandas as pd
import sqlite3
import os

DB_PATH = 'database/admissions.db'
EXCEL_PATH = 'College_Directory_Images_ApplyLinks.xlsx'

def sync_excel_to_db():
    if not os.path.exists(EXCEL_PATH):
        print(f"Excel file not found at {EXCEL_PATH}")
        return

    try:
        # Load the excel file, skipping the first row which is the title
        df = pd.read_excel(EXCEL_PATH, skiprows=1)
        
        # Connect to the database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Add image_url column if it doesn't exist
        try:
            cursor.execute("ALTER TABLE colleges ADD COLUMN image_url TEXT")
        except sqlite3.OperationalError:
            # Column already exists
            pass
        
        for _, row in df.iterrows():
            name = row['College Name']
            country = row['Country']
            image_url = row['College Image URL']
            apply_link = row['Application Link']
            portal = row['Admission Portal']
            
            # Update the colleges table with image and apply link if the college exists
            # Otherwise, we might want to insert it, but for now let's focus on updating
            
            # First, check if college exists
            cursor.execute("SELECT id FROM colleges WHERE name = ?", (name,))
            result = cursor.fetchone()
            
            if result:
                # Update existing college
                cursor.execute("""
                    UPDATE colleges 
                    SET country = COALESCE(?, country),
                        website = COALESCE(?, website),
                        application_portal = COALESCE(?, application_portal),
                        image_url = ?
                    WHERE name = ?
                """, (country, apply_link, portal, image_url, name))
            else:
                # Insert new college if it doesn't exist
                cursor.execute("""
                    INSERT INTO colleges (name, country, website, application_portal, image_url)
                    VALUES (?, ?, ?, ?, ?)
                """, (name, country, apply_link, portal, image_url))
        
        conn.commit()
        conn.close()
        print("Database synchronized with Excel data successfully.")
        
    except Exception as e:
        print(f"Error syncing database: {e}")

if __name__ == "__main__":
    sync_excel_to_db()
