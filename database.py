import os
import streamlit as st
from dotenv import load_dotenv

# Load local .env for development
load_dotenv()

# Use st.secrets in Streamlit Cloud, fallback to os.getenv for local
DATABASE_URL = st.secrets.get("DATABASE_URL") or os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL not set in environment or secrets")
print(f"DEBUG: Raw DATABASE_URL = {DATABASE_URL}")

# Parse URL components manually for explicit dialect
import urllib.parse
parsed_url = urllib.parse.urlparse(DATABASE_URL)
username = parsed_url.username
password = parsed_url.password
host = parsed_url.hostname
port = parsed_url.port
database = parsed_url.path[1:]  # Remove leading '/'
query = dict(urllib.parse.parse_qs(parsed_url.query))
sslmode = query.get("sslmode", ["require"])[0]

# Construct explicit connection string
connection_string = f"postgresql+psycopg2://{username}:{password}@{host}:{port}/{database}?sslmode={sslmode}"
print(f"DEBUG: Constructed connection string = {connection_string}")

# Create engine with explicit driver
try:
    engine = create_engine(connection_string, echo=True)
    print("DEBUG: Engine created successfully")
except Exception as e:
    print(f"DEBUG: Engine creation failed: {str(e)}")
    raise