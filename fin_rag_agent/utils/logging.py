import sys
from loguru import logger
from fin_rag_agent.config import settings

def get_logger(name: str):
    """
    Returns a configured logger instance.
    In this project, we use loguru which is a singleton, so 'name' isn't strictly used
    to separate instances like in stdlib logging, but we can use it for context binding
    if we want.
    """
    # Configure loguru (this usually happens once, but doing it here ensures it's set up)
    # We remove default handler and add one with our format/level
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.LOG_LEVEL.upper(),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>"
    )
    
    return logger.bind(name=name)

