import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from dotenv import load_dotenv


load_dotenv()


# Replace with your PostgreSQL/MySQL URL in .env later
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/ecommerce_db",
    # For quick testing without Postgres, uncomment below:
    # "sqlite:///./ecommerce.db"
)

# If using SQLite, pass connect_args={"check_same_thread": False}
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency that yields a synchronous DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- LATER: ASYNC DATABASE SETUP ---
# from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
# ASYNC_DATABASE_URL = "postgresql+asyncpg://postgres:password@localhost:5432/ecommerce_db"
# async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=False)
# AsyncSessionLocal = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
# async def get_async_db():
#     async with AsyncSessionLocal() as session:
#         yield session
