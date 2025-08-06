import os
import pandas as pd
import time
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path=".env")

def wait_for_postgres(max_retries=30, delay=2):
    """Wait for PostgreSQL to be ready"""
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB")
    
    db_url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 Attempting to connect to PostgreSQL (attempt {attempt + 1}/{max_retries})")
            engine = create_engine(db_url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ PostgreSQL is ready!")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            if attempt < max_retries - 1:
                print(f"⏳ Waiting {delay} seconds before retry...")
                time.sleep(delay)
            else:
                print("❌ Max retries reached. PostgreSQL is not available.")
                return False
    return False

def extract_data(filepath):
    print(f"🔍 Looking for file: {filepath}")
    if not os.path.exists(filepath):
        print(f"❌ File not found: {filepath}")
        data_dir = "/data"
        if os.path.exists(data_dir):
            files = os.listdir(data_dir)
            print(f"📁 Available files in {data_dir}: {files}")
        return None

    try:
        df = pd.read_csv(filepath)
        print(f"✅ Data Extraction completed. {len(df)} rows loaded.")
        print(f"📋 Original columns: {list(df.columns)}")
        return df
    except Exception as e:
        print(f"❌ Error reading CSV file: {e}")
        return None

def transform_data(df):
    if df is None:
        return None

    print("🔄 Starting data transformation...")
    df_clean = df.copy()
    
    # Standardize column names
    df_clean.columns = [col.strip().lower().replace(" ", "_").replace("-", "_") for col in df_clean.columns]
    print(f"📋 Transformed columns: {list(df_clean.columns)}")
    
    # Remove completely empty rows
    df_clean = df_clean.dropna(how='all')

    # Fix 'stop' column: replace blank strings and non-numeric with 0
    if 'stop' in df_clean.columns:
        df_clean['stop'] = (
            df_clean['stop']
            .astype(str)
            .str.strip()
            .replace('', '0')
            .apply(lambda x: int(x) if x.isdigit() else 0)
        )

    # Fix 'fare' column: clean and convert to float
    if 'fare' in df_clean.columns:
        df_clean['fare'] = (
            df_clean['fare']
            .astype(str)
            .str.replace(',', '')  # Remove commas if present
            .str.strip()
            .replace('', '0')
            .apply(lambda x: float(x) if x.replace('.', '', 1).isdigit() else 0.0)
        )

    print(f"✅ Data Transformation completed. {len(df_clean)} rows ready for loading.")
    print(f"📊 Sample data preview:")
    print(df_clean.head(2))
    return df_clean

def load_to_postgres(df, table_name="flight_data"):
    if df is None or df.empty:
        print("❌ No data to load")
        return False

    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB")

    print(f"🔍 Connecting to PostgreSQL at {host}:{port} db={db} user={user}")
    db_url = f"postgresql://{user}:{password}@{host}:{port}/{db}"

    try:
        engine = create_engine(db_url)
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ Connected to PostgreSQL: {version}")
        
        # Load data
        df.to_sql(table_name, engine, if_exists="replace", index=False)
        print(f"✅ Successfully loaded {len(df)} records into table '{table_name}'")
        
        # Verify data was loaded
        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            count = result.fetchone()[0]
            print(f"🔍 Verification: {count} rows found in table '{table_name}'")
        
        return True
        
    except Exception as e:
        print(f"❌ Error loading data to PostgreSQL: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Starting ETL Pipeline...")
    
    # Wait for PostgreSQL to be ready
    if not wait_for_postgres():
        print("❌ Cannot proceed without database connection")
        exit(1)
    
    # Run ETL pipeline
    file_path = "/data/flight_dataset.csv"  # path inside container
    df_raw = extract_data(file_path)
    
    if df_raw is not None:
        df_clean = transform_data(df_raw)
        success = load_to_postgres(df_clean)
        
        if success:
            print("🎉 ETL Pipeline completed successfully!")
        else:
            print("❌ ETL Pipeline failed during data loading")
            exit(1)
    else:
        print("❌ ETL Pipeline failed during data extraction")
        exit(1)