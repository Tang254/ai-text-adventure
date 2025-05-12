import logging
import os

def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Configure and return a named logger.
    """
    logger = logging.getLogger(name)

    logger.setLevel(level.upper())
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setLevel(level.upper())
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        ch.setFormatter(fmt)
        logger.addHandler(ch)
    return logger