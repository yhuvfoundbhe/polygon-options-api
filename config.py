import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    POLYGON_API_KEY = os.getenv('POLYGON_API_KEY')
    if not POLYGON_API_KEY:
        print("❌ ERROR: POLYGON_API_KEY environment variable is required!")
        print("💡 Please add your Polygon.io API key using Replit's Secrets tool:")
        print("   1. Go to Tools > Secrets")
        print("   2. Add Secret Key: POLYGON_API_KEY")
        print("   3. Add your Polygon.io API key as the value")
        print("   4. Restart your application")
        raise ValueError("POLYGON_API_KEY environment variable is required. Please add it in Replit Secrets.")
    
    SECRET_KEY = 'replit-verify=1f442a59-072f-4039-bf58-21f9a31299c8'
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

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