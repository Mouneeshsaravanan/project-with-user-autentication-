import os
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import User, ChatHistory  # Assuming ChatMessage is ChatHistory
import bcrypt

# Load local .env for development
load_dotenv()
print(f"DEBUG: .env loaded, os.getenv('DATABASE_URL') = {os.getenv('DATABASE_URL')}")
print(f"DEBUG: .env loaded, os.getenv('GEMINI_API_KEY') = {os.getenv('GEMINI_API_KEY')}")

# Use st.secrets in Streamlit Cloud, fallback to os.getenv for local
try:
    DATABASE_URL = st.secrets["DATABASE_URL"]
    print(f"DEBUG: Loaded DATABASE_URL from st.secrets")
except (KeyError, FileNotFoundError):
    DATABASE_URL = os.getenv("DATABASE_URL")
    print(f"DEBUG: Loaded DATABASE_URL from os.getenv")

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

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Initialize database (create tables)
def init_db():
    from models import Base
    Base.metadata.create_all(bind=engine)
    print("DEBUG: Database tables created")

# Password hashing utilities
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))