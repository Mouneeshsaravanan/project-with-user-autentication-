from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
import bcrypt
from dotenv import load_dotenv

load_dotenv()

# Load and debug DATABASE_URL
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL not set in environment")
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

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    messages = relationship("ChatMessage", back_populates="user")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    role = Column(String)
    content = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="messages")

def init_db():
    Base.metadata.create_all(bind=engine)

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))