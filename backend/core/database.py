"""Database configuration and session management."""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from .config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    connect_args={"connect_timeout": settings.DATABASE_CONNECT_TIMEOUT},
)

# Create a scoped session factory
SessionLocal = scoped_session(
    sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        expire_on_commit=False
    )
)

# Base class for models
Base = declarative_base()

def init_db():
    """
    Initialize the database by creating all tables.

    """
    from ..api.models import base  # noqa: F401 - Import models to ensure they are registered with SQLAlchemy
    
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully.")
    except Exception as e:
        print(f"Error creating database tables: {e}")
        raise

def get_db_session():
    """
    Get a database session.

    Example usage:
    ```python
    db = get_db_session()
    try:
        # Use the session
        result = db.query(...)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    """
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()

def get_db():
    """
    Dependency function for FastAPI to get a database session.
    
    Example usage in FastAPI route:
    ```
    @app.get("/items/")
    def read_items(db: Session = Depends(get_db)):
        return db.query(Item).all()
    ```
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
