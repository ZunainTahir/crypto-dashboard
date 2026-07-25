# Real-Time Crypto Dashboard

## Overview
A live cryptocurrency market dashboard built with FastAPI and WebSockets, streaming real-time price data, order book depth, and technical indicators (RSI, MACD, Bollinger Bands) directly from Binance's public API.

## Architecture
The backend acts as a WebSocket relay: it opens its own live connection to Binance's public WebSocket streams (candlesticks and order book depth), then re-broadcasts that data to connected browser clients. This is the standard architecture used by real trading platforms — the browser never talks to the exchange directly.

## Features
- Live candlestick chart (TradingView's Lightweight Charts library) with pan/zoom
- Real-time price updates via WebSocket (no polling)
- Server-side calculated indicators: RSI (14), MACD, Bollinger Bands
- Color-coded RSI (overbought/oversold visual signal)
- Volume bars synced to the price chart
- Live order book depth (top 10 bid/ask levels)
- 24h price change %, multiple symbols and timeframes (1m to 1d)
- Automatic WebSocket reconnection on disconnect

## Tech Stack
- **Backend:** FastAPI, Python, `websockets` library, `ta` (technical analysis indicators)
- **Frontend:** Jinja2, Tailwind CSS (CDN), Lightweight Charts, vanilla JavaScript
- **Data Source:** Binance public REST + WebSocket API (no authentication required)

## Run Locally
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Visit `http://127.0.0.1:8000`

## Notes
This uses Binance's public market data endpoints only — no API key, account access, or trading permissions are involved.

## Tools Used
Python, FastAPI, Uvicorn, websockets, pandas, ta, Jinja2, Tailwind CSS, TradingView Lightweight Charts