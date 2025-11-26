from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.exc import OperationalError
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

from fin_rag_agent.config.settings import settings
from fin_rag_agent.utils import get_logger

logger = get_logger(__name__)

# SQLAlchemy setup
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DB_ECHO,
    future=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()

def get_db() -> Session:
    """
    Dependency for getting a DB session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@retry(
    stop=stop_after_attempt(5),
    wait=wait_fixed(2),
    retry=retry_if_exception_type(OperationalError),
    reraise=True
)
def verify_connection():
    """
    Verifies database connection with retries.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection established.")
    except Exception as e:
        logger.warning(f"Database connection failed, retrying... Error: {e}")
        raise e

def init_db() -> None:
    """
    Create all database tables.
    """
    # Verify connection first
    try:
        verify_connection()
    except Exception as e:
        logger.error(f"Could not connect to database after retries: {e}")
        # We re-raise to let the caller decide (CLI handles it gracefully)
        raise e

    # Import models so they are registered with Base.metadata
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized.")
