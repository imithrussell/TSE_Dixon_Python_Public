"""
Logging file for TSED Dixon functions

"""

from pathlib import Path
import logging

def setup_logging(log_name="TSED_functions.log"):

    # Get folder where this file lives (shared across scripts)
    BASE_DIR = Path(__file__).resolve().parent
    
    LOG_DIR = BASE_DIR / "logs"
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    LOG_FILE = LOG_DIR / log_name

    # Avoid duplicate handlers if called multiple times 
    logger = logging.getLogger()
    if logger.hasHandlers():
        logger.handlers.clear()

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(),
        ]
    )

    return LOG_FILE