import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
from config import Config

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.databases = {
            'volume': [],
            'close': [],
            'low': [],
            'open': [],
            'high': []
        }

    def calculate_close_power(self, close: float, high: float, low: float) -> Tuple[float, float, float]:
        try:
            if high == low or high == close or (high - close) == 0:
                return 1.0, Config.CLOSE_POWER_MIN, Config.CLOSE_POWER_MAX

            close_power = close / (high - close)

            # Handle negative or infinite values
            if close_power <= 0 or not np.isfinite(close_power):
                close_power = 1.0

            min_close_power = Config.CLOSE_POWER_MIN
            max_close_power = Config.CLOSE_POWER_MAX

            return close_power, min_close_power, max_close_power
        except Exception as e:
            logger.warning(f"Error calculating close power: {e}")
            return 1.0, Config.CLOSE_POWER_MIN, Config.CLOSE_POWER_MAX

    def calculate_close_low_ratio(self, close: float, low: float) -> Tuple[float, float, float]:
        try:
            if low <= 0:
                return 1.0, Config.CLOSE_LOW_RATIO_MIN, Config.CLOSE_LOW_RATIO_MAX

            ratio = close / low
            min_ratio = Config.CLOSE_LOW_RATIO_MIN
            max_ratio = Config.CLOSE_LOW_RATIO_MAX

            return ratio, min_ratio, max_ratio
        except Exception as e:
            return 1.0, Config.CLOSE_LOW_RATIO_MIN, Config.CLOSE_LOW_RATIO_MAX

    def process_ohlcv_data(self, data: List[Dict]) -> Dict:
        if not data:
            return {}

        df = pd.DataFrame(data)
        df['t'] = pd.to_datetime(df['t'], unit='ms')

        results = {
            'volume_data': [],
            'close_data': [],
            'low_data': [],
            'open_data': [],
            'high_data': [],
            'calculations': []
        }

        for _, row in df.iterrows():
            volume = row.get('v', 0)
            close = row.get('c', 0)
            low = row.get('l', 0)
            open_price = row.get('o', 0)
            high = row.get('h', 0)
            timestamp = row['t']

            close_power, min_cp, max_cp = self.calculate_close_power(close, high, low)
            close_low_ratio, min_clr, max_clr = self.calculate_close_low_ratio(close, low)

            volume_entry = {
                'timestamp': timestamp,
                'value': volume,
                'min': volume * Config.VOLUME_MIN_MULTIPLIER,
                'max': volume * Config.VOLUME_MAX_MULTIPLIER
            }

            close_entry = {
                'timestamp': timestamp,
                'value': close,
                'min': close * Config.PRICE_MIN_MULTIPLIER,
                'max': close * Config.PRICE_MAX_MULTIPLIER
            }

            low_entry = {
                'timestamp': timestamp,
                'value': low,
                'min': low * Config.PRICE_MIN_MULTIPLIER,
                'max': low * Config.PRICE_MAX_MULTIPLIER
            }

            open_entry = {
                'timestamp': timestamp,
                'value': open_price,
                'min': open_price * Config.PRICE_MIN_MULTIPLIER,
                'max': open_price * Config.PRICE_MAX_MULTIPLIER
            }

            high_entry = {
                'timestamp': timestamp,
                'value': high,
                'min': high * Config.PRICE_MIN_MULTIPLIER,
                'max': high * Config.PRICE_MAX_MULTIPLIER
            }

            calculation_entry = {
                'timestamp': timestamp,
                'close_power': close_power,
                'close_power_min': min_cp,
                'close_power_max': max_cp,
                'close_low_ratio': close_low_ratio,
                'close_low_ratio_min': min_clr,
                'close_low_ratio_max': max_clr
            }

            results['volume_data'].append(volume_entry)
            results['close_data'].append(close_entry)
            results['low_data'].append(low_entry)
            results['open_data'].append(open_entry)
            results['high_data'].append(high_entry)
            results['calculations'].append(calculation_entry)

        return results

    def get_date_range(self, years_back: int = 2) -> Tuple[str, str]:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years_back * 365)

        return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')

    def validate_data(self, data: Dict) -> bool:
        """Validate that the data contains the required structure"""
        if not data:
            logger.warning("No data provided to validate")
            return False

        if not isinstance(data, dict):
            logger.warning(f"Data is not a dict: {type(data)}")
            return False

        if 'results' not in data:
            logger.warning(f"No 'results' key in data. Keys: {data.keys()}")
            return False

        if not data['results']:
            logger.warning("Results array is empty")
            return False

        # Check if results contain expected fields
        for i, result in enumerate(data['results'][:3]):  # Check first 3 items
            required_fields = ['o', 'h', 'l', 'c', 'v', 't']
            missing_fields = [field for field in required_fields if field not in result]
            if missing_fields:
                logger.warning(f"Result {i} missing fields: {missing_fields}. Available: {result.keys()}")
                return False

        logger.info(f"Data validation passed. {len(data['results'])} results available")
        return True
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def get_date_range(self, years_back: int = 2) -> Tuple[str, str]:
        """Get date range for data fetching"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years_back * 365)

        return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')

    def validate_data(self, data) -> bool:
        """Validate API response data"""
        if not data:
            return False

        if isinstance(data, dict):
            return 'results' in data and isinstance(data['results'], list)

        return False

    def process_ohlcv_data(self, results: List[Dict]) -> Dict:
        """Process OHLCV data and calculate metrics"""
        if not results:
            return {
                'open_data': [],
                'high_data': [],
                'low_data': [],
                'close_data': [],
                'volume_data': [],
                'calculations': []
            }

        processed = {
            'open_data': [],
            'high_data': [],
            'low_data': [],
            'close_data': [],
            'volume_data': [],
            'calculations': []
        }

        for result in results:
            timestamp = datetime.fromtimestamp(result.get('t', 0) / 1000)

            open_val = result.get('o', 0)
            high_val = result.get('h', 0)
            low_val = result.get('l', 0)
            close_val = result.get('c', 0)
            volume_val = result.get('v', 0)

            processed['open_data'].append({
                'timestamp': timestamp,
                'value': open_val
            })
            processed['high_data'].append({
                'timestamp': timestamp,
                'value': high_val
            })
            processed['low_data'].append({
                'timestamp': timestamp,
                'value': low_val
            })
            processed['close_data'].append({
                'timestamp': timestamp,
                'value': close_val
            })
            processed['volume_data'].append({
                'timestamp': timestamp,
                'value': volume_val
            })

            # Calculate metrics
            close_power, _, _ = self.calculate_close_power(close_val, high_val, low_val)
            close_low_ratio, _, _ = self.calculate_close_low_ratio(close_val, low_val)

            processed['calculations'].append({
                'timestamp': timestamp,
                'close_power': close_power,
                'close_low_ratio': close_low_ratio
            })

        return processed

    def calculate_close_power(self, close: float, high: float, low: float) -> Tuple[float, float, float]:
        """Calculate close power ratio"""
        try:
            if high <= close:
                close_power = float('inf')  # Perfect close at high
            else:
                close_power = close / (high - close) if (high - close) > 0 else 0

            return close_power, 0.1, 10.0  # min, max ranges
        except (ZeroDivisionError, ValueError):
            return 0.0, 0.1, 10.0

    def calculate_close_low_ratio(self, close: float, low: float) -> Tuple[float, float, float]:
        """Calculate close to low ratio"""
        try:
            close_low_ratio = close / low if low > 0 else 1.0
            return close_low_ratio, 1.0, 5.0  # min, max ranges
        except (ZeroDivisionError, ValueError):
            return 1.0, 1.0, 5.0