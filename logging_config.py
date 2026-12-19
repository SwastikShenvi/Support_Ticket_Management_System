
import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler

log_dir = Path(os.getenv('LOG_DIR', 'logs'))
log_dir.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger('support_tickets')
logger.setLevel(logging.INFO)

if not logger.handlers:
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(name)s | %(message)s'
    )

    file_handler = RotatingFileHandler(
        log_dir / 'application.log',
        maxBytes=2_000_000,
        backupCount=3,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

# Allow pytest caplog and parent logging handlers to capture messages
logger.propagate = True

# Never log passwords, hashes, cookies, secrets, or request bodies.
