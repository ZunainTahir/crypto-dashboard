from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import httpx
import asyncio
import websockets
import json
import pandas as pd
import ta
import sys

app = FastAPI(title="Crypto Dashboard")
templates = Jinja2Templates(directory="templates")

BINANCE_REST = "https://api.binance.com/api/v3/klines"
BINANCE_WS = "wss://stream.binance.com:9443/ws"

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})

@app.get("/api/ticker")
async def get_ticker(symbol: str = "BTCUSDT"):
    """24h price change % from Binance's ticker endpoint."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.binance.com/api/v3/ticker/24hr",
            params={"symbol": symbol.upper()}
        )
        data = resp.json()
    return {
        "price_change_percent": float(data["priceChangePercent"]),
        "volume": float(data["volume"])
    }

@app.get("/api/history")
async def get_history(symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 200):
    """REST endpoint: fetch historical candles + compute indicators, so chart isn't empty on load."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(BINANCE_REST, params={
            "symbol": symbol.upper(), "interval": interval, "limit": limit
        })
        raw = resp.json()

    df = pd.DataFrame(raw, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_asset_volume", "trades",
        "taker_buy_base", "taker_buy_quote", "ignore"
    ])
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)

    # Compute indicators using the 'ta' library
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    bb = ta.volatility.BollingerBands(df["close"], window=20)
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_lower"] = bb.bollinger_lband()
    df["bb_mid"] = bb.bollinger_mavg()

    df = df.fillna(0)

    candles = [{
        "time": int(row.open_time / 1000),
        "open": row.open, "high": row.high, "low": row.low, "close": row.close
    } for row in df.itertuples()]

    indicators = {
        "rsi": [{"time": int(row.open_time / 1000), "value": row.rsi} for row in df.itertuples()],
        "macd": [{"time": int(row.open_time / 1000), "value": row.macd} for row in df.itertuples()],
        "macd_signal": [{"time": int(row.open_time / 1000), "value": row.macd_signal} for row in df.itertuples()],
        "bb_upper": [{"time": int(row.open_time / 1000), "value": row.bb_upper} for row in df.itertuples()],
        "bb_lower": [{"time": int(row.open_time / 1000), "value": row.bb_lower} for row in df.itertuples()],
    }

    return {"candles": candles, "indicators": indicators}

# WebSocket route for order book depth
@app.websocket("/ws/depth/{symbol}")
async def websocket_depth(websocket: WebSocket, symbol: str):
    await websocket.accept()
    stream_url = f"{BINANCE_WS}/{symbol.lower()}@depth20@100ms"

    try:
        async with websockets.connect(stream_url) as binance_ws:
            while True:
                message = await binance_ws.recv()
                data = json.loads(message)
                try:
                    await websocket.send_json({
                        "bids": data["bids"][:10],
                        "asks": data["asks"][:10]
                    })
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"Depth WebSocket error: {e}")


# WebSocket route for Time interval
@app.websocket("/ws/{symbol}/{interval}")
async def websocket_relay(websocket: WebSocket, symbol: str, interval: str):
    await websocket.accept()
    stream_url = f"{BINANCE_WS}/{symbol.lower()}@kline_{interval}"

    try:
        async with websockets.connect(stream_url) as binance_ws:
            while True:
                message = await binance_ws.recv()
                data = json.loads(message)
                k = data["k"]
                candle_update = {
                    "time": int(k["t"] / 1000),
                    "open": float(k["o"]),
                    "high": float(k["h"]),
                    "low": float(k["l"]),
                    "close": float(k["c"]),
                    "is_closed": k["x"]
                }
                try:
                    await websocket.send_json(candle_update)
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket error: {e}")
