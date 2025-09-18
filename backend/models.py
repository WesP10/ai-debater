from sqlalchemy import Column, String, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

Base = declarative_base()

class DebateSession(Base):
    __tablename__ = 'debate_sessions'

    id = Column(String, primary_key=True)
    question = Column(Text)
    agents = Column(Text)  # JSON string
    turns = Column(Text)   # JSON string
    status = Column(String)  # e.g., 'created', 'active'

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///debates.db')
engine = create_engine(DATABASE_URL)
Base.metadata.create_all(engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
