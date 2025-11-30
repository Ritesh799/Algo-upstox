# Algo Trading System - Upstox API

Professional algorithmic trading system for Options trading on Nifty50, BankNifty, Sensex, and Natural Gas using EMA strategies.

## Features

- ✅ **EMA-Based Strategies**: 33, 77, 222 EMA with (O+H+L+C)/4
- ✅ **Premium Filtering**: Automatic option selection based on premium ranges
- ✅ **Iceberg Orders**: Smart order splitting for large quantities (>50 lots)
- ✅ **Auto Token Refresh**: Daily access token management
- ✅ **WebSocket Integration**: Real-time data for sub-minute timeframes
- ✅ **Multi-Instrument Support**: Trade 4 instruments simultaneously
- ✅ **Configurable Timeframes**: 5s, 15s, 30s, 1m, 2m, 4m, 5m

## Tech Stack

- **Backend**: FastAPI (Python 3.10+)
- **Broker API**: Upstox v2
- **Data Processing**: Pandas, NumPy
- **Real-time Data**: WebSocket
- **Scheduling**: APScheduler

## Installation

### 1. Clone Repository

```bash
git clone <your-repo-url>
cd algo_trading_upstox
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your Upstox API credentials
```

### 5. Create Required Directories

```bash
mkdir -p tokens logs
```

## Configuration

### Environment Variables

Edit `.env`:

```env
UPSTOX_API_KEY=your_api_key
UPSTOX_API_SECRET=your_api_secret
UPSTOX_REDIRECT_URI=http://localhost:8000/callback
UPSTOX_ACCOUNT_ID=SDT419
```

### Get Upstox API Credentials

1. Register at [Upstox Developer Console](https://api.upstox.com/)
2. Create new app
3. Copy API Key and Secret
4. Set redirect URI to `http://localhost:8000/callback`

## Usage

### 1. Start the Server

```bash
python app/main.py
```

Or using uvicorn:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Authenticate with Upstox

Visit: `http://localhost:8000/auth/login`

This will redirect to Upstox login. After authentication, you'll be redirected back with access token saved.

### 3. Configure Instruments

**Single Instrument:**

```bash
curl -X POST "http://localhost:8000/config/instrument" \
  -H "Content-Type: application/json" \
  -d '{
    "instrument": "NIFTY50",
    "start_time": "09:30:00",
    "end_time": "15:15:00",
    "lot_size": 75,
    "timeframe": "1m",
    "trade_direction": "BOTH",
    "enabled": true
  }'
```

**Bulk Configuration:**

```bash
curl -X POST "http://localhost:8000/config/bulk" \
  -H "Content-Type: application/json" \
  -d '{
    "instruments": {
      "NIFTY50": {
        "instrument": "NIFTY50",
        "start_time": "09:30:00",
        "end_time": "15:15:00",
        "lot_size": 50,
        "timeframe": "5m",
        "trade_direction": "BUY"
      },
      "BANKNIFTY": {
        "instrument": "BANKNIFTY",
        "start_time": "09:30:00",
        "end_time": "15:15:00",
        "lot_size": 30,
        "timeframe": "2m",
        "trade_direction": "SELL"
      }
    }
  }'
```

### 4. Start Trading

```bash
curl -X POST "http://localhost:8000/trading/start"
```

### 5. Monitor Status

```bash
curl "http://localhost:8000/trading/status"
```

### 6. Stop Trading

```bash
curl -X POST "http://localhost:8000/trading/stop"
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/auth/login` | Upstox OAuth login |
| GET | `/callback` | OAuth callback handler |
| POST | `/config/instrument` | Configure single instrument |
| POST | `/config/bulk` | Configure multiple instruments |
| GET | `/config/{instrument}` | Get instrument config |
| POST | `/trading/start` | Start trading engine |
| POST | `/trading/stop` | Stop trading engine |
| GET | `/trading/status` | Get current status |
| GET | `/positions` | Get open positions |
| POST | `/positions/exit-all` | Exit all positions |

## Strategy Details

### Buy Strategy

**Entry:**
- First trade: 77 EMA crosses above 222 EMA
- Subsequent: 33 EMA crosses above 77 EMA (when 222 EMA below both)

**Exit:**
- 77 EMA crosses below 33 EMA

**Premium Range:**
- Nifty50: ₹70-₹100
- BankNifty: ₹280-₹320
- Sensex: ₹140-₹180
- Natural Gas: ₹5-₹10

### Sell Strategy

**Entry:**
- First trade: 222 EMA crosses above 77 EMA
- Subsequent: 77 EMA crosses below 33 EMA

**Exit:**
- 33 EMA crosses above 77 EMA

**Premium Range:**
- Nifty50: ₹100-₹140
- BankNifty: ₹320-₹400
- Sensex: ₹180-₹220
- Natural Gas: ₹10-₹15

## Logging

Logs are saved in `logs/` directory with daily rotation:
- Console: Color-coded real-time logs
- File: Detailed logs with timestamps

## Safety Features

1. **Time Window Control**: Trades only within specified hours
2. **Market Hours Check**: Validates market is open
3. **Iceberg Orders**: Prevents order rejection for large quantities
4. **Position Tracking**: Monitors all open positions
5. **Error Handling**: Comprehensive exception handling
6. **Rate Limiting**: Delays between iceberg orders

## Production Deployment

### Using Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "app/main.py"]
```

### Using Systemd

```ini
[Unit]
Description=Algo Trading System
After=network.target

[Service]
Type=simple
User=trader
WorkingDirectory=/home/trader/algo_trading_upstox
Environment="PATH=/home/trader/algo_trading_upstox/venv/bin"
ExecStart=/home/trader/algo_trading_upstox/venv/bin/python app/main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### Token Issues
- Access tokens expire daily
- Re-authenticate via `/auth/login`
- Check `tokens/access_token.json`

### WebSocket Connection
- Verify access token is valid
- Check firewall settings
- Review logs for connection errors

### Order Failures
- Verify sufficient margin
- Check lot sizes are within limits
- Ensure market is open

## License

Proprietary - All rights reserved

## Support

For issues and questions:
- Email: support@yourcompany.com
- GitHub Issues: [Create Issue](https://github.com/yourrepo/issues)