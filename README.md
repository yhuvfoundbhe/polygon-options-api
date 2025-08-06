# Options API - Production Ready with Frontend Integration

## Files to Upload to Replit

1. app.py - Main Flask API application with frontend integration
2. config.py - Configuration management  
3. polygon_client.py - Polygon.io API client
4. data_processor.py - Logic diagram calculations
5. requirements.txt - Python dependencies
6. .replit - Replit configuration
7. README.md - This file
8. templates/index.html - Frontend interface
9. static/js/scanner.js - Frontend JavaScript
10. static/css/custom.css - Frontend styling

## Environment Variables (Optional)

Set these in Replit's Secrets tab if you want to customize:

- DEBUG = False
- CLOSE_POWER_MIN = 0.1
- CLOSE_POWER_MAX = 10.0
- CLOSE_LOW_RATIO_MIN = 1.0
- CLOSE_LOW_RATIO_MAX = 5.0
- VOLUME_MIN_MULTIPLIER = 0.5
- VOLUME_MAX_MULTIPLIER = 2.0
- PRICE_MIN_MULTIPLIER = 0.8
- PRICE_MAX_MULTIPLIER = 1.2

## API Endpoints

### Frontend Interface
```
GET /
```

### Health Check
```
GET /api/health
```

### Options Contracts
```
GET /api/options/contracts?underlying=AAPL&contract_type=call&expiration_date=2024-01-19
```

### Generate Option Ticker
```
POST /api/options/ticker
Content-Type: application/json

{
    "symbol": "AAPL",
    "expiration": "2024-01-19",
    "contract_type": "call",
    "strike": 150.0
}
```

### Options OHLCV Data (2 Years Historical)
```
GET /api/options/ohlcv?ticker=O:AAPL240119C00150000&years_back=2&timeframe=day
```

### Scan Options (Frontend Integration)
```
POST /api/scan-options
Content-Type: application/json

{
    "tickers": ["O:AAPL240119C00150000"],
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "close_power": 1.0,
    "lod_min": 1.0,
    "lod_max": 5.0
}
```

### Calculate Metrics
```
POST /api/calculations
Content-Type: application/json

{
    "close": 150.00,
    "high": 155.00,
    "low": 145.00
}
```

## Frontend Integration

The frontend is now fully integrated with the Polygon API:

- **Web Interface**: Visit the root URL `/` to access the scanner interface
- **Real-time Scanning**: Uses Polygon.io for live options data
- **Filtering**: Apply Close Power and Close/Low Ratio filters
- **Results Display**: Table view with sorting and export capabilities
- **Responsive Design**: Works on desktop and mobile devices

## Features

- **Complete Frontend**: Full web interface for options scanning
- **Polygon.io Integration**: Real-time options data from Polygon API
- **Expired Options Data**: 2 years historical OHLCV
- **Logic Diagram Calculations**: Close Power & Close/Low Ratio with min/max ranges
- **Production Ready**: Error handling, retry logic, logging
- **CORS Enabled**: Works with any frontend
- **Min/Max Ranges**: Configurable ranges for each OHLCV component
- **Export Functionality**: Download results as Excel files

## Logic Diagram Implementation

- **Close Power**: COD / (HOD - COD) where COD = Close of Day, HOD = High of Day
- **Close/Low Ratio**: Close / Low with configurable min/max ranges
- **Database Flow**: Volume → Close → Low → Open → High
- **Min/Max Ranges**: Each OHLCV component has configurable min/max multipliers

## Deploy

1. Upload all 10 files to Replit
2. Set environment variables in Secrets (optional)
3. Click Run
4. Your API and frontend are live at the root URL

## Usage

1. **Access the Scanner**: Go to your Replit URL (e.g., `https://your-replit-url.repl.co`)
2. **Enter Tickers**: Add option tickers in Polygon format (e.g., `O:AAPL240119C00150000`)
3. **Set Date Range**: Choose your scanning period
4. **Configure Filters**: Set Close Power and Close/Low Ratio thresholds
5. **Start Scan**: Click "Start Scan" to begin
6. **View Results**: Results appear in the table below
7. **Export Data**: Download results as Excel file 