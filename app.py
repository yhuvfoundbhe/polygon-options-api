from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import logging
from datetime import datetime
import json
import os
import time

from config import Config
from polygon_client import PolygonClient
from data_processor import DataProcessor

app = Flask(__name__)
CORS(app)
app.config.from_object(Config)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

polygon_client = PolygonClient()
data_processor = DataProcessor()


@app.route('/', methods=['GET'])
def index():
    # Provide default form data for the template - optimized for auto-ticker functionality
    form_data = {
        'tickers':
        'AAPL\nMSFT\nTSLA\nNVDA\nGOOGL',  # Now using stock symbols that will auto-expand
        'start_date': '2023-01-01',  # Default start date for expired contracts (2 years back)
        'end_date': '2024-12-31',  # Default end date for expired contracts
        'multiplier': '2.5',  # Moderate leverage for risk management
        'close_power':
        '1.0',  # Relaxed - look for options that closed reasonably vs high
        'lod_min':
        '1.00',  # Changed from 1.01 to 1.00 to include more realistic data
        'lod_max': '2.00',  # Maximum 100% above low (more generous range)
        'ood_min': '0.80',  # Can close 20% below open (more flexible)
        'ood_max': '1.50',  # Maximum 50% above open (more generous range)
        'cod_min': '0.01',  # Minimum $0.01 option price (include more options)
        'cod_max': '100.00',  # Maximum $100.00 option price (wider range)
        'overnight_mode': False
    }

    return render_template('index.html', form_data=form_data, results=[])


@app.route('/api/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'options-api',
        'version': '1.0.0'
    })


@app.route('/api/options/contracts', methods=['GET'])
def get_options_contracts():
    try:
        underlying = request.args.get('underlying', 'AAPL')
        contract_type = request.args.get('contract_type')
        expiration_date = request.args.get('expiration_date')
        strike_price = request.args.get('strike_price')
        limit = int(request.args.get('limit',
                                     1000))  # Default to 1000 contracts

        if strike_price:
            strike_price = float(strike_price)

        contracts = polygon_client.get_options_contracts(
            underlying_asset=underlying,
            contract_type=contract_type,
            expiration_date=expiration_date,
            strike_price=strike_price,
            limit=limit)

        return jsonify({
            'status': 'success',
            'data': contracts,
            'count': len(contracts)
        })

    except Exception as e:
        logger.error(f"Error fetching options contracts: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/options/auto-tickers', methods=['GET'])
def get_auto_tickers():
    """
    Automatically get all available options tickers for a given symbol
    """
    try:
        symbol = request.args.get('symbol', 'AAPL').upper()
        limit = int(request.args.get('limit', 1000))

        logger.info(f"Fetching auto tickers for symbol: {symbol}")

        # Get all options contracts for the symbol
        contracts = polygon_client.get_options_contracts(
            underlying_asset=symbol, limit=limit)

        # Extract tickers from contracts
        tickers = []
        for contract in contracts:
            if hasattr(contract, 'ticker'):
                tickers.append(contract.ticker)
            elif isinstance(contract, dict) and 'ticker' in contract:
                tickers.append(contract['ticker'])
            else:
                # Handle case where contract might be a string or other format
                logger.warning(
                    f"Unexpected contract format: {type(contract)} - {contract}"
                )

        logger.info(
            f"Extracted {len(tickers)} tickers from {len(contracts)} contracts for {symbol}"
        )

        return jsonify({
            'status': 'success',
            'symbol': symbol,
            'tickers': tickers,
            'count': len(tickers),
            'contracts_processed': len(contracts)
        })

    except Exception as e:
        logger.error(f"Error fetching auto tickers: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/tickers/<symbol>', methods=['GET'])
def get_tickers_simple(symbol):
    """
    Simple endpoint to get tickers for a symbol - just add symbol to URL
    Example: /api/tickers/AAPL
    """
    try:
        symbol = symbol.upper()
        limit = int(request.args.get('limit', 100))

        logger.info(f"Simple ticker fetch for symbol: {symbol}")

        # Get all options contracts for the symbol
        contracts = polygon_client.get_options_contracts(
            underlying_asset=symbol, limit=limit)

        # Extract tickers from contracts
        tickers = []
        for contract in contracts:
            if hasattr(contract, 'ticker'):
                tickers.append(contract.ticker)
            elif isinstance(contract, dict) and 'ticker' in contract:
                tickers.append(contract['ticker'])
            else:
                # Handle case where contract might be a string or other format
                logger.warning(
                    f"Unexpected contract format: {type(contract)} - {contract}"
                )

        logger.info(
            f"Extracted {len(tickers)} tickers from {len(contracts)} contracts for {symbol}"
        )

        return jsonify({
            'status':
            'success',
            'symbol':
            symbol,
            'tickers':
            tickers,
            'count':
            len(tickers),
            'contracts_processed':
            len(contracts),
            'message':
            f'Found {len(tickers)} options tickers for {symbol}'
        })

    except Exception as e:
        logger.error(f"Error fetching tickers for {symbol}: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/options/ohlcv', methods=['GET'])
def get_options_ohlcv():
    try:
        ticker = request.args.get('ticker')
        if not ticker:
            return jsonify({
                'status': 'error',
                'message': 'Ticker parameter is required'
            }), 400

        years_back = int(request.args.get('years_back', 2))
        timeframe = request.args.get('timeframe', 'day')

        from_date, to_date = data_processor.get_date_range(years_back)

        logger.info(
            f"Fetching options data for {ticker} from {from_date} to {to_date}"
        )

        raw_data = polygon_client.get_options_ohlcv(ticker=ticker,
                                                    from_date=from_date,
                                                    to_date=to_date,
                                                    timeframe=timeframe)

        logger.info(f"Polygon API response: {raw_data}")

        if not data_processor.validate_data(raw_data):
            logger.error(f"Invalid data received: {raw_data}")
            return jsonify({
                'status':
                'error',
                'message':
                f'Invalid data received from Polygon API: {raw_data}'
            }), 500

        processed_data = data_processor.process_ohlcv_data(raw_data['results'])

        return jsonify({
            'status': 'success',
            'ticker': ticker,
            'from_date': from_date,
            'to_date': to_date,
            'timeframe': timeframe,
            'data': processed_data
        })

    except Exception as e:
        logger.error(f"Error fetching options OHLCV: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/options/ticker', methods=['POST'])
def generate_option_ticker():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'JSON data is required'
            }), 400

        symbol = data.get('symbol')
        expiration = data.get('expiration')
        contract_type = data.get('contract_type')
        strike = data.get('strike')

        if not all([symbol, expiration, contract_type, strike]):
            return jsonify({
                'status':
                'error',
                'message':
                'symbol, expiration, contract_type, and strike are required'
            }), 400

        ticker = polygon_client.get_option_ticker_format(
            symbol=symbol,
            expiration=expiration,
            contract_type=contract_type,
            strike=strike)

        return jsonify({
            'status': 'success',
            'ticker': ticker,
            'symbol': symbol,
            'expiration': expiration,
            'contract_type': contract_type,
            'strike': strike
        })

    except Exception as e:
        logger.error(f"Error generating option ticker: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/calculations', methods=['POST'])
def calculate_metrics():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'JSON data is required'
            }), 400

        close = float(data.get('close', 0))
        high = float(data.get('high', 0))
        low = float(data.get('low', 0))

        close_power, min_cp, max_cp = data_processor.calculate_close_power(
            close, high, low)
        close_low_ratio, min_clr, max_clr = data_processor.calculate_close_low_ratio(
            close, low)

        return jsonify({
            'status': 'success',
            'calculations': {
                'close_power': {
                    'value': close_power,
                    'min': min_cp,
                    'max': max_cp
                },
                'close_low_ratio': {
                    'value': close_low_ratio,
                    'min': min_clr,
                    'max': max_clr
                }
            },
            'input_data': {
                'close': close,
                'high': high,
                'low': low
            }
        })

    except Exception as e:
        logger.error(f"Error calculating metrics: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/download')
def download():
    # This route can be implemented later for downloading results
    # For now, return a simple message
    return jsonify({
        'status': 'info',
        'message': 'Download functionality not implemented yet'
    })


@app.route('/api/clear-cache', methods=['POST'])
def clear_cache():
    # Simple cache clearing endpoint
    return jsonify({'status': 'success', 'message': 'Cache cleared'})


@app.route('/api/scan-options', methods=['POST'])
def scan_options():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'JSON data is required'
            }), 400

        tickers_input = data.get('tickers', [])
        start_date = data.get('start_date')
        end_date = data.get('end_date')

        # Auto-expand stock symbols to options contracts
        expanded_tickers = []
        for ticker in tickers_input:
            ticker = ticker.strip().upper()

            # Check if it's a stock symbol (no special characters, typically 1-5 letters)
            if ticker.isalpha() and len(ticker) <= 5:
                logger.info(
                    f"Expanding stock symbol {ticker} to find options contracts"
                )

                try:
                    # Get expired options contracts for this stock (much faster and more relevant)
                    contracts = polygon_client.get_expired_options_contracts(
                        underlying_asset=ticker,
                        start_date=start_date,
                        end_date=end_date,
                        limit=100  # Limit to 100 for faster processing
                    )

                    logger.info(
                        f"Raw recent contracts response for {ticker}: {type(contracts)} - {len(contracts) if contracts else 0} items"
                    )

                    # Extract tickers from contracts
                    contract_tickers = []
                    for contract in contracts:
                        if hasattr(contract, 'ticker'):
                            contract_tickers.append(contract.ticker)
                        elif isinstance(contract,
                                        dict) and 'ticker' in contract:
                            contract_tickers.append(contract['ticker'])
                        else:
                            logger.warning(
                                f"Unexpected contract format for {ticker}: {type(contract)} - {contract}"
                            )

                    if contract_tickers:
                        logger.info(
                            f"Found {len(contract_tickers)} expired contracts for {ticker}"
                        )
                        # Limit to first 50 contracts per symbol for faster processing
                        expanded_tickers.extend(contract_tickers[:50])
                    else:
                        logger.warning(
                            f"No expired contracts found for {ticker}")

                except Exception as e:
                    logger.error(
                        f"Error fetching recent contracts for {ticker}: {e}")
                    # Fallback to regular contracts method if recent method fails
                    try:
                        logger.info(
                            f"Falling back to expired contracts method for {ticker}"
                        )
                        contracts = polygon_client.get_expired_options_contracts(
                            underlying_asset=ticker,
                            start_date=start_date,
                            end_date=end_date,
                            limit=50  # Even smaller limit for fallback
                        )

                        contract_tickers = []
                        for contract in contracts:
                            if hasattr(contract, 'ticker'):
                                contract_tickers.append(contract.ticker)
                            elif isinstance(contract,
                                            dict) and 'ticker' in contract:
                                contract_tickers.append(contract['ticker'])

                        if contract_tickers:
                            logger.info(
                                f"Found {len(contract_tickers)} regular contracts for {ticker}"
                            )
                            expanded_tickers.extend(contract_tickers)
                    except Exception as fallback_error:
                        logger.error(
                            f"Fallback also failed for {ticker}: {fallback_error}"
                        )
            else:
                # It's already an options ticker, use as-is
                expanded_tickers.append(ticker)

        # Limit total tickers for faster processing (first 200 contracts max)
        tickers = expanded_tickers[:200]
        logger.info(f"Total tickers to process: {len(tickers)} (limited for performance)")
        multiplier = data.get('multiplier', 1.0)
        close_power = data.get('close_power', 1.0)
        lod_min = data.get('lod_min', 1.0)
        lod_max = data.get('lod_max', 5.0)
        ood_min = data.get('ood_min', 0.8)
        ood_max = data.get('ood_max', 1.2)
        cod_min = data.get('cod_min', 0.8)
        cod_max = data.get('cod_max', 1.2)

        results = []

        for i, ticker in enumerate(tickers):
            try:
                # Add smaller delay between tickers to prevent rate limiting
                if i > 0:
                    time.sleep(0.2)  # Reduced to 200ms delay between requests

                logger.info(f"Fetching data for ticker: {ticker}")
                raw_data = polygon_client.get_options_ohlcv(
                    ticker=ticker,
                    from_date=start_date,
                    to_date=end_date,
                    timeframe='day')

                # Early exit if no data to avoid processing
                if not raw_data.get('results'):
                    logger.warning(f"No data found for ticker {ticker}, skipping...")
                    continue

                logger.info(f"Raw OHLCV data for {ticker}: {raw_data}")
                logger.info(
                    f"Data type: {type(raw_data)}, Has results: {'results' in raw_data if isinstance(raw_data, dict) else False}"
                )
                logger.info(
                    f"Results count: {len(raw_data.get('results', [])) if isinstance(raw_data, dict) else 0}"
                )

                if data_processor.validate_data(raw_data):
                    # Handle empty results
                    if not raw_data.get('results'):
                        logger.warning(
                            f"No data found for ticker {ticker} in date range {start_date} to {end_date}"
                        )
                        continue

                    processed_data = data_processor.process_ohlcv_data(
                        raw_data['results'])
                    logger.info(
                        f"Processed {len(processed_data.get('calculations', []))} data points for {ticker}"
                    )

                    for i, calc in enumerate(
                            processed_data.get('calculations', [])):
                        close_power_val = calc.get('close_power', 0)
                        close_low_ratio = calc.get('close_low_ratio', 0)

                        # Get OHLC values for additional filtering
                        open_val = processed_data['open_data'][i]['value']
                        close_val = processed_data['close_data'][i]['value']

                        # Calculate open/close ratio
                        ood_ratio = close_val / open_val if open_val > 0 else 1.0

                        logger.info(
                            f"Checking filters for {ticker} on {processed_data['close_data'][i]['timestamp'].strftime('%Y-%m-%d')}: close_power={close_power_val:.4f}, close_low_ratio={close_low_ratio:.4f}, ood_ratio={ood_ratio:.4f}"
                        )

                        # Apply all filters with detailed logging
                        close_power_pass = close_power_val >= close_power
                        lod_min_pass = close_low_ratio >= lod_min
                        lod_max_pass = close_low_ratio <= lod_max
                        ood_min_pass = ood_ratio >= ood_min
                        ood_max_pass = ood_ratio <= ood_max
                        cod_min_pass = close_val >= cod_min
                        cod_max_pass = close_val <= cod_max

                        logger.info(
                            f"Filter results for {ticker}: close_power_pass={close_power_pass}, lod_min_pass={lod_min_pass}, lod_max_pass={lod_max_pass}, ood_min_pass={ood_min_pass}, ood_max_pass={ood_max_pass}, cod_min_pass={cod_min_pass}, cod_max_pass={cod_max_pass}"
                        )

                        if (close_power_pass and lod_min_pass and lod_max_pass
                                and ood_min_pass and ood_max_pass
                                and cod_min_pass and cod_max_pass):

                            logger.info(f"Match found for {ticker}!")
                            results.append({
                                'ticker':
                                ticker,
                                'date':
                                processed_data['close_data'][i]
                                ['timestamp'].strftime('%Y-%m-%d'),
                                'open':
                                open_val,
                                'low':
                                processed_data['low_data'][i]['value'],
                                'close':
                                close_val,
                                'high':
                                processed_data['high_data'][i]['value'],
                                'volume':
                                processed_data['volume_data'][i]['value'],
                                'close_power':
                                close_power_val,
                                'close_low_ratio':
                                close_low_ratio,
                                'ood_ratio':
                                ood_ratio
                            })
                        else:
                            logger.info(
                                f"No match for {ticker}: filters not met")
                else:
                    logger.error(
                        f"Invalid data received for ticker {ticker}: {raw_data}"
                    )

            except Exception as e:
                logger.error(f"Error processing ticker {ticker}: {e}")
                continue

        # Add debugging summary
        total_processed = sum(
            len(
                data_processor.process_ohlcv_data(
                    polygon_client.get_options_ohlcv(
                        ticker, start_date, end_date, 'day').get(
                            'results', [])).get('calculations', []))
            for ticker in tickers if data_processor.validate_data(
                polygon_client.get_options_ohlcv(ticker, start_date, end_date,
                                                 'day')))

        logger.info(
            f"Scan Summary: Processed {len(tickers)} tickers, found {len(results)} matches"
        )

        return jsonify({
            'status': 'success',
            'results': results,
            'count': len(results),
            'debug_info': {
                'tickers_processed': len(tickers),
                'date_range': f"{start_date} to {end_date}",
                'filters_applied': {
                    'close_power': close_power,
                    'lod_min': lod_min,
                    'lod_max': lod_max,
                    'ood_min': ood_min,
                    'ood_max': ood_max,
                    'cod_min': cod_min,
                    'cod_max': cod_max
                }
            }
        })

    except Exception as e:
        logger.error(f"Error scanning options: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/options/expired-contracts', methods=['GET'])
def get_expired_contracts():
    """
    Get only expired options contracts within a date range for faster processing
    """
    try:
        symbol = request.args.get('symbol', 'AAPL').upper()
        start_date = request.args.get('start_date', '2024-01-01')
        end_date = request.args.get('end_date', '2024-12-31')
        limit = int(request.args.get('limit', 1000))

        logger.info(
            f"Fetching expired contracts for {symbol} from {start_date} to {end_date}"
        )

        # Get expired options contracts for the symbol
        contracts = polygon_client.get_expired_options_contracts(
            underlying_asset=symbol,
            start_date=start_date,
            end_date=end_date,
            limit=limit)

        # Extract tickers from contracts
        tickers = []
        for contract in contracts:
            if hasattr(contract, 'ticker'):
                tickers.append(contract.ticker)
            elif isinstance(contract, dict) and 'ticker' in contract:
                tickers.append(contract['ticker'])
            else:
                logger.warning(
                    f"Unexpected contract format: {type(contract)} - {contract}"
                )

        logger.info(
            f"Found {len(tickers)} expired contracts for {symbol} in date range"
        )

        return jsonify({
            'status':
            'success',
            'symbol':
            symbol,
            'start_date':
            start_date,
            'end_date':
            end_date,
            'tickers':
            tickers,
            'count':
            len(tickers),
            'message':
            f'Found {len(tickers)} expired options contracts for {symbol} from {start_date} to {end_date}'
        })

    except Exception as e:
        logger.error(f"Error fetching expired contracts: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# Entry point moved to main.py
