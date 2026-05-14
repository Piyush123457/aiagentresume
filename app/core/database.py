from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
from app.core.config import settings
import os

# Ensure data directory exists
os.makedirs("./data", exist_ok=True)

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class CandidateScore(Base):
    __tablename__ = "candidate_scores"

    id = Column(Integer, primary_key=True, index=True)
    candidate_name = Column(String, index=True)
    email = Column(String, index=True, nullable=True)
    
    # Scores
    skills_score = Column(Float)
    experience_score = Column(Float)
    education_score = Column(Float)
    projects_score = Column(Float)
    communication_score = Column(Float)
    
    weighted_total = Column(Float)
    recommendation = Column(String) # Strong Hire, Hire, Maybe, Reject
    
    # Justification JSON string
    justifications = Column(Text)
    
    # HR Override
    is_overridden = Column(Integer, default=0) # 0 False, 1 True
    hr_override_score = Column(Float, nullable=True)
    hr_override_reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# Create tables
Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
