import json
from pathlib import Path
from typing import Sequence
from datetime import datetime

from fin_rag_agent.scrapers.base_scraper import ScrapedItem
from fin_rag_agent.utils import get_logger

logger = get_logger("raw_store")

def save_scraped_items(items: Sequence[ScrapedItem], *, base_dir: str) -> Path:
    """
    Save scraped items into a timestamped JSONL file under `base_dir`.

    Args:
        items: The list of ScrapedItem objects to save.
        base_dir: The directory where the file should be saved.

    Returns:
        The path to the file that was written.
    """
    # Ensure base_dir exists
    directory = Path(base_dir)
    directory.mkdir(parents=True, exist_ok=True)

    # Create filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_scraped.jsonl"
    file_path = directory / filename

    count = 0
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            for item in items:
                # Using Pydantic's model_dump to serialize
                # mode='json' ensures dates etc are JSON serializable
                json_line = item.model_dump_json()
                f.write(json_line + "\n")
                count += 1
        
        logger.info(f"Saved {count} items to {file_path}")
        return file_path

    except Exception as e:
        logger.error(f"Failed to save items to {file_path}: {e}")
        raise e

