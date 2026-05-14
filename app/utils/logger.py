import logging
import sys

def get_logger(name: str) -> logging.Logger:
    """Creates a configured logger instance."""
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console Handler
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
        # File Handler
        try:
            fh = logging.FileHandler('data/app.log')
            fh.setFormatter(formatter)
            logger.addHandler(fh)
        except Exception:
            pass # Fails gracefully if no write access
            
    return logger
