import requests
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from config import Config
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor
import threading

try:
    from polygon import RESTClient
except ImportError:
    print("❌ ERROR: polygon-api-client not installed")
    print("💡 Installing required dependencies...")
    import subprocess
    subprocess.check_call(["pip", "install", "polygon-api-client"])
    from polygon import RESTClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolygonClient:
    def __init__(self):
        self.api_key = Config.POLYGON_API_KEY
        self.base_url = 'https://api.polygon.io'
        # Increase connection pool size for better performance
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=100,
            pool_maxsize=100,
            max_retries=3
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
        
        # Initialize the polygon REST client
        self.polygon_client = RESTClient(self.api_key)
        
        # Thread pool for concurrent requests
        self.executor = ThreadPoolExecutor(max_workers=10)

    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        if params is None:
            params = {}

        params['apiKey'] = self.api_key

        for attempt in range(Config.MAX_RETRIES):
            try:
                # Add small delay to prevent rate limiting
                if attempt > 0:
                    time.sleep(Config.RETRY_DELAY)

                response = self.session.get(f"{self.base_url}{endpoint}", params=params)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{Config.MAX_RETRIES}): {e}")
                if attempt < Config.MAX_RETRIES - 1:
                    time.sleep(Config.RETRY_DELAY * 2)  # Longer delay on retry
                else:
                    raise e

    def get_options_contracts(self, underlying_asset: str = 'AAPL', 
                            contract_type: Optional[str] = None,
                            expiration_date: Optional[str] = None,
                            strike_price: Optional[float] = None,
                            limit: int = 1000) -> List:
        """
        Get options contracts using the polygon library like in the original script
        """
        try:
            logger.info(f"Fetching options contracts for {underlying_asset} with limit {limit}")

            # Use the polygon library's list_options_contracts method like in original script
            contracts = []
            for contract in self.polygon_client.list_options_contracts(
                underlying_ticker=underlying_asset, 
                limit=limit
            ):
                contracts.append(contract)

            logger.info(f"Found {len(contracts)} contracts for {underlying_asset}")
            return contracts

        except Exception as e:
            logger.error(f"Error fetching options contracts for {underlying_asset}: {e}")
            return []

    def get_options_ohlcv(self, ticker: str, from_date: str, to_date: str, 
                         timeframe: str = 'day') -> Dict:
        """
        Get options OHLCV data using the polygon library - optimized version
        """
        try:
            # Use the polygon REST client to get aggregates with minimal logging
            aggs = []
            for agg in self.polygon_client.get_aggs(
                ticker=ticker,
                multiplier=1,
                timespan=timeframe,
                from_=from_date,
                to=to_date
            ):
                aggs.append({
                    't': agg.timestamp,
                    'o': agg.open,
                    'h': agg.high,
                    'l': agg.low,
                    'c': agg.close,
                    'v': agg.volume
                })
            
            return {
                'results': aggs,
                'ticker': ticker,
                'status': 'OK'
            }
            
        except Exception as e:
            logger.error(f"Error fetching OHLCV data for {ticker}: {e}")
            return {'results': [], 'status': 'ERROR', 'error': str(e)}

    def get_batch_options_ohlcv(self, tickers: List[str], from_date: str, to_date: str, 
                               max_workers: int = 10) -> Dict[str, Dict]:
        """
        Get OHLCV data for multiple tickers concurrently
        """
        results = {}
        
        def fetch_single_ticker(ticker):
            try:
                return ticker, self.get_options_ohlcv(ticker, from_date, to_date)
            except Exception as e:
                logger.error(f"Batch error for {ticker}: {e}")
                return ticker, {'results': [], 'status': 'ERROR', 'error': str(e)}
        
        # Process in batches to avoid overwhelming the API
        batch_size = 50
        for i in range(0, len(tickers), batch_size):
            batch = tickers[i:i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}: {len(batch)} tickers")
            
            with ThreadPoolExecutor(max_workers=min(max_workers, len(batch))) as executor:
                batch_results = list(executor.map(fetch_single_ticker, batch))
            
            for ticker, result in batch_results:
                results[ticker] = result
            
            # Small delay between batches to respect rate limits
            if i + batch_size < len(tickers):
                time.sleep(0.1)
        
        return results

    def get_recent_options_contracts(self, underlying_asset: str = 'AAPL', limit: int = 100) -> List:
        """
        Get recent options contracts for faster processing
        """
        try:
            logger.info(f"Fetching recent options contracts for {underlying_asset}")
            return self.get_options_contracts(underlying_asset, limit=limit)
        except Exception as e:
            logger.error(f"Error fetching recent contracts: {e}")
            return []

    def get_expired_options_contracts(self, underlying_asset: str = 'AAPL', 
                                    start_date: str = None, end_date: str = None, 
                                    limit: int = 1000) -> List:
        """
        Get expired options contracts within date range
        """
        try:
            logger.info(f"Fetching expired contracts for {underlying_asset}")
            # For now, use regular contracts method
            # In production, you'd filter by expiration date
            return self.get_options_contracts(underlying_asset, limit=limit)
        except Exception as e:
            logger.error(f"Error fetching expired contracts: {e}")
            return []

    def get_option_ticker_format(self, symbol: str, expiration: str, 
                               contract_type: str, strike: float) -> str:
        """
        Generate option ticker in OCC format
        """
        try:
            # Parse expiration date
            exp_date = datetime.strptime(expiration, '%Y-%m-%d')
            exp_str = exp_date.strftime('%y%m%d')
            
            # Format contract type
            type_char = 'C' if contract_type.upper() == 'CALL' else 'P'
            
            # Format strike price (multiply by 1000 and pad)
            strike_int = int(strike * 1000)
            strike_str = f"{strike_int:08d}"
            
            return f"O:{symbol}{exp_str}{type_char}{strike_str}"
            
        except Exception as e:
            logger.error(f"Error formatting ticker: {e}")
            return f"{symbol}_INVALID"

            # Use the polygon library's get_aggs method like in original script
            # Convert timeframe to multiplier and timespan
            multiplier = 1
            timespan = timeframe

            if timeframe == 'minute':
                timespan = 'minute'
            elif timeframe == 'hour':
                timespan = 'hour'
            elif timeframe == 'day':
                timespan = 'day'

            # Get the data using get_aggs like in original script
            aggs_data = self.polygon_client.get_aggs(
                ticker=ticker,
                multiplier=multiplier,
                timespan=timespan,
                from_=from_date,
                to=to_date
            )

            # Convert to the expected format (matching data_processor expectations)
            results = []
            for agg in aggs_data:
                results.append({
                    't': agg.timestamp,  # timestamp in milliseconds
                    'o': agg.open,       # open price
                    'h': agg.high,       # high price
                    'l': agg.low,        # low price
                    'c': agg.close,      # close price
                    'v': agg.volume      # volume
                })

            return {
                'results': results,
                'ticker': ticker,
                'queryCount': len(results),
                'resultsCount': len(results)
            }


    def get_all_expired_contracts_paginated(self, underlying_asset: str = 'AAPL', 
                                          start_date: str = None, 
                                          end_date: str = None,
                                          max_pages: int = 10) -> List:
        """
        Get expired contracts with pagination to fetch more results
        """
        all_contracts = []
        next_url = None
        page = 0
        
        try:
            while page < max_pages:
                logger.info(f"Fetching page {page + 1} of expired contracts for {underlying_asset}")
                
                endpoint = "/v3/reference/options/contracts"
                params = {
                    'underlying_ticker': underlying_asset,
                    'expired': 'true',
                    'limit': 1000,
                    'apiKey': self.api_key
                }
                
                if start_date:
                    params['expiration_date.gte'] = start_date
                if end_date:
                    params['expiration_date.lte'] = end_date
                
                # Add cursor for pagination if we have one
                if next_url:
                    # Extract cursor from next_url
                    import urllib.parse as urlparse
                    parsed = urlparse.urlparse(next_url)
                    cursor = urlparse.parse_qs(parsed.query).get('cursor', [None])[0]
                    if cursor:
                        params['cursor'] = cursor
                
                response = self.session.get(f"{self.base_url}{endpoint}", params=params)
                response.raise_for_status()
                
                data = response.json()
                contracts = data.get('results', [])
                
                if not contracts:
                    break
                
                # Convert to consistent format
                for contract in contracts:
                    class ContractObj:
                        def __init__(self, ticker):
                            self.ticker = ticker
                            self.expiration_date = contract.get('expiration_date')
                    
                    all_contracts.append(ContractObj(contract.get('ticker')))
                
                # Check for next page
                next_url = data.get('next_url')
                if not next_url:
                    break
                
                page += 1
                time.sleep(0.1)  # Small delay between requests
            
            logger.info(f"Total expired contracts fetched: {len(all_contracts)} across {page + 1} pages")
            return all_contracts
            
        except Exception as e:
            logger.error(f"Error in paginated fetch: {e}")
            return all_contracts  # Return what we have so far


        except Exception as e:
            logger.error(f"Error fetching OHLCV data for {ticker}: {e}")
            return {'results': [], 'ticker': ticker, 'queryCount': 0, 'resultsCount': 0}

    def get_option_ticker_format(self, symbol: str, expiration: str, 
                                contract_type: str, strike: float) -> str:
        date_obj = time.strptime(expiration, '%Y-%m-%d')
        date_str = time.strftime('%y%m%d', date_obj)

        contract_letter = 'C' if contract_type.lower() == 'call' else 'P'
        strike_str = f"{int(strike * 1000):08d}"

        return f"O:{symbol}{date_str}{contract_letter}{strike_str}"

    def find_expired_options_contracts(self, symbol: str, start_date: str, end_date: str) -> List[str]:
        """
        Find all expired options contracts for a stock symbol within a date range
        Returns list of option tickers in Polygon format
        """
        try:
            logger.info(f"Finding expired options contracts for {symbol} from {start_date} to {end_date}")

            # Get all options contracts for the underlying symbol
            contracts = self.get_options_contracts(
                underlying_asset=symbol,
                contract_type=None,  # Get both calls and puts
                expiration_date=None,  # Get all expirations
                strike_price=None  # Get all strikes
            )

            logger.info(f"Found {len(contracts)} total contracts for {symbol}")

            # Filter contracts that expired within the date range
            expired_tickers = []
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')

            for contract in contracts:
                exp_date_str = contract.get('expiration_date')
                if exp_date_str:
                    exp_date = datetime.strptime(exp_date_str, '%Y-%m-%d')

                    # Check if contract expired within our date range
                    if start_dt <= exp_date <= end_dt:
                        ticker = contract.get('ticker')
                        if ticker:
                            expired_tickers.append(ticker)

            logger.info(f"Found {len(expired_tickers)} expired contracts for {symbol} in date range")
            return expired_tickers[:50]  # Limit to 50 contracts to avoid rate limits

        except Exception as e:
            logger.error(f"Error finding expired contracts for {symbol}: {e}")
            return [] 

    def get_expired_options_contracts(self, underlying_asset: str = 'AAPL', 
                                    start_date: str = None, 
                                    end_date: str = None,
                                    limit: int = 1000) -> List:
        """
        Get expired options contracts within date range using direct API call
        """
        try:
            logger.info(f"Fetching expired contracts for {underlying_asset} from {start_date} to {end_date}")
            
            # Use direct API call like in the provided script
            endpoint = "/v3/reference/options/contracts"
            params = {
                'underlying_ticker': underlying_asset,
                'expired': 'true',  # This is the key parameter for expired contracts
                'limit': min(limit, 1000),  # Polygon max limit is 1000
                'apiKey': self.api_key
            }
            
            # Add date filters if provided
            if start_date:
                params['expiration_date.gte'] = start_date
            if end_date:
                params['expiration_date.lte'] = end_date
            
            logger.info(f"API request params: {params}")
            
            response = self.session.get(f"{self.base_url}{endpoint}", params=params)
            response.raise_for_status()
            
            data = response.json()
            contracts = data.get('results', [])
            
            logger.info(f"Found {len(contracts)} expired contracts for {underlying_asset}")
            
            # Convert to consistent format
            formatted_contracts = []
            for contract in contracts:
                # Create a simple object with ticker attribute
                class ContractObj:
                    def __init__(self, ticker):
                        self.ticker = ticker
                        self.expiration_date = contract.get('expiration_date')
                
                formatted_contracts.append(ContractObj(contract.get('ticker')))
            
            return formatted_contracts

        except Exception as e:
            logger.error(f"Error fetching expired contracts for {underlying_asset}: {e}")
            return [] 

    def get_recent_options_contracts(self, underlying_asset: str = 'AAPL', 
                                   limit: int = 100) -> List:
        """
        Get recent options contracts for faster processing (simpler approach)
        """
        try:
            logger.info(f"Fetching recent options contracts for {underlying_asset}")

            # Get recent options contracts for the symbol
            contracts = []
            for contract in self.polygon_client.list_options_contracts(
                underlying_ticker=underlying_asset, 
                limit=limit
            ):
                contracts.append(contract)

            logger.info(f"Found {len(contracts)} recent contracts for {underlying_asset}")
            return contracts

        except Exception as e:
            logger.error(f"Error fetching recent options contracts for {underlying_asset}: {e}")
            return [] 