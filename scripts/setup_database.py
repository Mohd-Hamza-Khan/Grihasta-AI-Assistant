import os
import sqlite3
import pandas as pd

DB_PATH = 'grihasta.db'
EXCEL_PATH = 'grihasta_practice_data.xlsx'
SCHEMA_PATH = 'practice_schema.sql'

def setup_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing {DB_PATH}")

    # Connect to SQLite
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Execute schema
    print(f"Executing schema from {SCHEMA_PATH}...")
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    cursor.executescript(schema_sql)
    conn.commit()

    # Read Excel file
    print(f"Reading Excel file {EXCEL_PATH}...")
    xls = pd.ExcelFile(EXCEL_PATH)
    print("Sheet names found:", xls.sheet_names)

    # Map sheets to tables
    # Usually sheet names match table names or are similar
    # Let's inspect and map each sheet
    for sheet_name in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet_name)
        # Normalize table name: lowercase, replace spaces/hyphens with underscores
        table_name = sheet_name.strip().lower().replace(' ', '_').replace('-', '_')

        print(f"Processing sheet '{sheet_name}' -> table '{table_name}' ({len(df)} rows)")

        # Handle specific table transformations if needed
        if table_name == 'stores':
            # columns: store_id, store_name, city, state, opened_on, opens_at, closes_at, weekly_off, phone, has_experience_zone
            # Convert boolean fields if necessary
            if 'has_experience_zone' in df.columns:
                df['has_experience_zone'] = df['has_experience_zone'].astype(int)
        elif table_name == 'products':
            if 'assembly_included' in df.columns:
                df['assembly_included'] = df['assembly_included'].astype(int)
        elif table_name == 'variants':
            if 'is_sellable' in df.columns:
                df['is_sellable'] = df['is_sellable'].astype(int)

        # Write to sqlite table
        try:
            df.to_sql(table_name, conn, if_exists='append', index=False)
            print(f"Successfully inserted {len(df)} rows into {table_name}")
        except Exception as e:
            print(f"Error inserting into {table_name}: {e}")

    conn.commit()

    # Verify row counts
    print("\n--- Database Verification ---")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    for (tbl,) in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {tbl}")
        count = cursor.fetchone()[0]
        print(f"Table '{tbl}': {count} rows")

    conn.close()
    print("Database setup completed successfully!")

if __name__ == '__main__':
    setup_database()
