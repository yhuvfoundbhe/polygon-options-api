import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    POLYGON_API_KEY = 'pAIn66C0pvSwpj52WJcF40Ov_inJ3CcP'
    SECRET_KEY = 'replit-verify=1f442a59-072f-4039-bf58-21f9a31299c8'
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # API Configuration for better performance
    MAX_RETRIES = 2
    RETRY_DELAY = 0.1  # Minimal delay for faster processing
    BATCH_SIZE = 50    # Process in batches
    MAX_WORKERS = 10   # Concurrent workers
    
    # Filter Configuration
    CLOSE_POWER_MIN = 0.1
    CLOSE_POWER_MAX = 10.0
    CLOSE_LOW_RATIO_MIN = 1.0
    CLOSE_LOW_RATIO_MAX = 5.0
    
    # Data multipliers
    VOLUME_MIN_MULTIPLIER = 0.1
    VOLUME_MAX_MULTIPLIER = 10.0
    PRICE_MIN_MULTIPLIER = 0.1
    PRICE_MAX_MULTIPLIER = 10.0

    DEFAULT_TIMEFRAME = 'day'
    DEFAULT_LIMIT = 500
    MAX_RETRIES = 3
    RETRY_DELAY = 1

    CLOSE_POWER_MIN = float(os.getenv('CLOSE_POWER_MIN', '0.1'))
    CLOSE_POWER_MAX = float(os.getenv('CLOSE_POWER_MAX', '10.0'))
    CLOSE_LOW_RATIO_MIN = float(os.getenv('CLOSE_LOW_RATIO_MIN', '1.0'))
    CLOSE_LOW_RATIO_MAX = float(os.getenv('CLOSE_LOW_RATIO_MAX', '5.0'))

    VOLUME_MIN_MULTIPLIER = float(os.getenv('VOLUME_MIN_MULTIPLIER', '0.5'))
    VOLUME_MAX_MULTIPLIER = float(os.getenv('VOLUME_MAX_MULTIPLIER', '2.0'))
    PRICE_MIN_MULTIPLIER = float(os.getenv('PRICE_MIN_MULTIPLIER', '0.8'))
    PRICE_MAX_MULTIPLIER = float(os.getenv('PRICE_MAX_MULTIPLIER', '1.2')) 