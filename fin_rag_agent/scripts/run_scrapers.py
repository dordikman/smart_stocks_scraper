import sys
from fin_rag_agent.config import settings
from fin_rag_agent.utils import get_logger
from fin_rag_agent.scrapers.runner import run_all_scrapers_sync
from fin_rag_agent.storage.raw_store import save_scraped_items
from fin_rag_agent.db.session import SessionLocal, init_db
from fin_rag_agent.db.repositories import bulk_insert_articles_from_scraped_items

logger = get_logger("run_scrapers")

def main():
    """
    Entrypoint to run all scrapers, save raw results, and persist to DB.
    """
    logger.info("Starting scraper job...")
    
    try:
        # Run scrapers
        items = run_all_scrapers_sync()
        
        if not items:
            logger.warning("No items were scraped.")
            return

        # 1. Save raw JSONL
        file_path = save_scraped_items(items, base_dir=settings.RAW_DATA_DIR)
        logger.info(f"Saved raw data to: {file_path}")

        # 2. Persist to DB
        logger.info("Initializing DB connection...")
        try:
            # Ensure tables exist (good for dev, optional for prod if using Alembic)
            init_db()
            
            with SessionLocal() as db:
                count = bulk_insert_articles_from_scraped_items(db, items)
                logger.info(f"Successfully inserted {count} articles into DB.")
                
        except Exception as e:
            logger.error(f"Database persistence failed: {e}")
            # We don't exit here, because raw data was saved successfully.
        
        print(f"\n--- Scraper Run Complete ---")
        print(f"Items Scraped: {len(items)}")
        print(f"Raw File: {file_path}")
        print(f"----------------------------\n")

    except Exception as e:
        logger.critical(f"Scraper job failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
