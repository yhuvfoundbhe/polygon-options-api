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
        if not data:
            return False

        if isinstance(data, dict):
            # Check for error status first
            if data.get('status') == 'ERROR':
                return False

            # Accept valid responses even if results are empty
            if 'results' in data:
                if data.get('status') in ['OK', 'DELAYED']:
                    return True
                # Also accept if results key exists (even if empty)
                return True

        return False 