from sqlalchemy import (
    create_engine, Column, Integer, String,
    DateTime, ForeignKey, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker, relationship
from datetime import datetime

DB_FILE = "sqlite:///habits.db"

engine = create_engine(
    DB_FILE,
    connect_args={"check_same_thread": False}
)

db_session = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
)

Base = declarative_base()
Base.query = db_session.query_property()

def init_db():
    Base.metadata.create_all(bind=engine)

class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    entries = relationship(
        "Entry",
        backref="habit",
        cascade="all, delete-orphan"
    )


class Entry(Base):
    __tablename__ = "entries"

    id = Column(Integer, primary_key=True)
    habit_id = Column(Integer, ForeignKey("habits.id"), nullable=False)
    date = Column(String, nullable=False)  # YYYY-MM-DD
    count = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("habit_id", "date", name="uq_habit_date"),
    )
