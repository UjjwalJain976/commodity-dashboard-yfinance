from datetime import datetime
import time

import requests
import yfinance as yf
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

FRANKFURTER_URL = "https://api.frankfurter.dev/v2/rates"

YFINANCE_SYMBOLS = {
    "gold": "GC=F",
    "silver": "SI=F",
    "crude_oil": "CL=F",
    "natural_gas": "NG=F",
    "copper": "HG=F",
    "wheat": "ZW=F",
    "corn": "ZC=F",
    "coffee": "KC=F",
}

COMMODITY_DISPLAY_NAMES = {
    "gold": "Gold",
    "silver": "Silver",
    "crude_oil": "Crude Oil",
    "natural_gas": "Natural Gas",
    "copper": "Copper",
    "wheat": "Wheat",
    "corn": "Corn",
    "coffee": "Coffee",
}

API_ORIGINAL_UNITS = {
    "gold": "USD per troy ounce",
    "silver": "USD per troy ounce",
    "crude_oil": "USD per barrel",
    "natural_gas": "USD per MMBtu",
    "copper": "USD per pound",
    "wheat": "US cents per bushel",
    "corn": "US cents per bushel",
    "coffee": "US cents per pound",
}

API_CONVERTED_UNITS = {
    "gold": "INR per troy ounce",
    "silver": "INR per troy ounce",
    "crude_oil": "INR per barrel",
    "natural_gas": "INR per MMBtu",
    "copper": "INR per pound",
    "wheat": "INR per bushel",
    "corn": "INR per bushel",
    "coffee": "INR per pound",
}

CENTS_BASED_COMMODITIES = {"wheat", "corn", "coffee"}

COMMODITY_SYMBOLS = {
    "Gold": "GC=F",
    "Silver": "SI=F",
    "Crude Oil": "CL=F",
    "Natural Gas": "NG=F",
    "Copper": "HG=F",
    "Wheat": "ZW=F",
    "Corn": "ZC=F",
    "Coffee": "KC=F",
}

COMMODITY_UNITS = {
    "Gold": "USD per troy ounce",
    "Silver": "USD per troy ounce",
    "Crude Oil": "USD per barrel",
    "Natural Gas": "USD per MMBtu",
    "Copper": "USD per pound",
    "Wheat": "US cents per bushel",
    "Corn": "US cents per bushel",
    "Coffee": "US cents per pound",
}

USD_PRICE_MULTIPLIERS = {
    "Gold": 1,
    "Silver": 1,
    "Crude Oil": 1,
    "Natural Gas": 1,
    "Copper": 1,
    "Wheat": 0.01,
    "Corn": 0.01,
    "Coffee": 0.01,
}

CONVERTED_UNITS = {
    "Gold": "INR per troy ounce",
    "Silver": "INR per troy ounce",
    "Crude Oil": "INR per barrel",
    "Natural Gas": "INR per MMBtu",
    "Copper": "INR per pound",
    "Wheat": "INR per bushel",
    "Corn": "INR per bushel",
    "Coffee": "INR per pound",
}

INVESTOR_NOTE = (
    "This is global futures data converted approximately into INR. It may not match "
    "Indian MCX, NCDEX, mandi, or city-wise retail prices."
)

HISTORY_PERIODS = {
    "7d": "7d",
    "30d": "1mo",
    "90d": "3mo",
    "1y": "1y",
}

CACHE_TTL_SECONDS = 300
history_cache = {}
usd_inr_cache = {"rate": None, "timestamp": 0}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/price")
def get_price():
    commodity_name = normalize_commodity_name(request.args.get("commodity", "Gold"))

    if commodity_name is None:
        return jsonify({"error": "Commodity not found"}), 404

    ticker = COMMODITY_SYMBOLS[commodity_name]

    try:
        history = fetch_yfinance_history(ticker, "1mo")
    except Exception:
        return jsonify({"error": "Unable to fetch commodity futures data from Yahoo Finance right now."}), 503

    usd_inr_rate = get_usd_inr_rate()
    if isinstance(usd_inr_rate, str):
        return jsonify({"error": usd_inr_rate}), 503

    if history.empty or "Close" not in history:
        return jsonify({"error": "No recent futures data found for this commodity."}), 404

    close_prices = history["Close"].dropna()
    if close_prices.empty:
        return jsonify({"error": "No valid closing prices found for this commodity."}), 404

    latest_price = float(close_prices.iloc[-1])
    latest_time = close_prices.index[-1]
    usd_multiplier = USD_PRICE_MULTIPLIERS[commodity_name]
    latest_price_usd = latest_price * usd_multiplier
    approx_inr = latest_price_usd * usd_inr_rate

    chart = {
        "labels": [format_chart_date(index) for index in close_prices.index[-10:]],
        "values": [round(float(value) * usd_multiplier, 2) for value in close_prices.tail(10)],
    }

    return jsonify(
        {
            "commodity": commodity_name,
            "ticker": ticker,
            "latest_price_usd": f"${latest_price_usd:,.2f}",
            "usd_inr_rate": f"Rs. {usd_inr_rate:,.4f}",
            "approx_inr_price": f"Rs. {approx_inr:,.2f}",
            "unit": COMMODITY_UNITS[commodity_name],
            "last_updated": format_updated_time(latest_time),
            "chart": chart,
        }
    )


@app.route("/api/latest")
def get_latest():
    commodity_key = normalize_commodity_key(request.args.get("commodity", ""))

    if commodity_key is None:
        return jsonify({"error": "Invalid commodity"}), 400

    yahoo_symbol = YFINANCE_SYMBOLS[commodity_key]

    try:
        history = fetch_yfinance_history(yahoo_symbol, "1mo")
    except Exception:
        return jsonify({"error": "yfinance data unavailable"}), 503

    if history.empty or "Close" not in history:
        return jsonify({"error": "yfinance data unavailable"}), 503

    close_prices = history["Close"].dropna()
    if close_prices.empty:
        return jsonify({"error": "Empty price data"}), 404

    usd_inr_rate = get_usd_inr_rate()
    if isinstance(usd_inr_rate, str):
        return jsonify({"error": "USD-INR API unavailable", "message": usd_inr_rate}), 503

    latest_price_original = float(close_prices.iloc[-1])
    price_usd = convert_original_price_to_usd(commodity_key, latest_price_original)
    price_inr = price_usd * usd_inr_rate

    return jsonify(
        {
            "commodity_name": COMMODITY_DISPLAY_NAMES[commodity_key],
            "yahoo_symbol": yahoo_symbol,
            "latest_price_original": round(latest_price_original, 4),
            "price_usd": round(price_usd, 4),
            "usd_inr_rate": round(usd_inr_rate, 4),
            "price_inr": round(price_inr, 4),
            "original_unit": API_ORIGINAL_UNITS[commodity_key],
            "converted_unit": API_CONVERTED_UNITS[commodity_key],
            "last_updated": format_updated_time(close_prices.index[-1]),
            "note": INVESTOR_NOTE,
        }
    )


@app.route("/api/history")
def get_history():
    commodity_key = normalize_commodity_key(request.args.get("commodity", ""))
    period = request.args.get("period", "30d").strip().lower()

    if commodity_key is None:
        return jsonify({"error": "Invalid commodity"}), 400

    if period not in HISTORY_PERIODS:
        return jsonify({"error": "Invalid period", "supported_periods": list(HISTORY_PERIODS.keys())}), 400

    yahoo_symbol = YFINANCE_SYMBOLS[commodity_key]

    try:
        history = fetch_yfinance_history(yahoo_symbol, HISTORY_PERIODS[period])
    except Exception:
        return jsonify({"error": "yfinance data unavailable"}), 503

    if history.empty or "Close" not in history:
        return jsonify({"error": "Historical price data unavailable"}), 404

    close_prices = history["Close"].dropna()
    if close_prices.empty:
        return jsonify({"error": "Empty historical price data"}), 404

    usd_inr_rate = get_usd_inr_rate()
    if isinstance(usd_inr_rate, str):
        return jsonify({"error": "USD-INR API unavailable", "message": usd_inr_rate}), 503

    labels = [format_history_date(index) for index in close_prices.index]
    prices_usd = [round(convert_original_price_to_usd(commodity_key, float(price)), 4) for price in close_prices]
    prices_inr = [round(price * usd_inr_rate, 4) for price in prices_usd]

    return jsonify(
        {
            "commodity_name": COMMODITY_DISPLAY_NAMES[commodity_key],
            "yahoo_symbol": yahoo_symbol,
            "labels": labels,
            "prices_usd": prices_usd,
            "prices_inr": prices_inr,
            "usd_inr_rate_used": round(usd_inr_rate, 4),
            "original_unit": API_ORIGINAL_UNITS[commodity_key],
            "converted_unit": API_CONVERTED_UNITS[commodity_key],
            "period": period,
            "note": INVESTOR_NOTE,
        }
    )


@app.route("/api/dashboard")
def get_dashboard_data():
    commodity_name = normalize_commodity_name(request.args.get("commodity", ""))
    period = request.args.get("period", "30d").strip().lower()

    if commodity_name is None:
        return jsonify({"error": "Invalid commodity"}), 400

    if period not in HISTORY_PERIODS:
        return jsonify({"error": "Invalid period", "supported_periods": list(HISTORY_PERIODS.keys())}), 400

    yahoo_symbol = COMMODITY_SYMBOLS[commodity_name]

    try:
        history = fetch_yfinance_history(yahoo_symbol, HISTORY_PERIODS[period])
    except Exception:
        return jsonify({"error": "yfinance data unavailable"}), 503

    if history.empty or "Close" not in history:
        return jsonify({"error": "Historical price data unavailable"}), 404

    close_prices = history["Close"].dropna()
    if close_prices.empty:
        return jsonify({"error": "Empty price data"}), 404

    usd_inr_rate = get_usd_inr_rate()
    if isinstance(usd_inr_rate, str):
        return jsonify({"error": "USD-INR API unavailable", "message": usd_inr_rate}), 503

    usd_multiplier = USD_PRICE_MULTIPLIERS[commodity_name]
    latest_price_original = float(close_prices.iloc[-1])
    price_usd = latest_price_original * usd_multiplier
    price_inr = price_usd * usd_inr_rate
    prices_usd = [round(float(price) * usd_multiplier, 4) for price in close_prices]
    prices_inr = [round(price * usd_inr_rate, 4) for price in prices_usd]

    return jsonify(
        {
            "commodity_name": commodity_name,
            "yahoo_symbol": yahoo_symbol,
            "latest_price_original": round(latest_price_original, 4),
            "price_usd": round(price_usd, 4),
            "usd_inr_rate": round(usd_inr_rate, 4),
            "price_inr": round(price_inr, 4),
            "original_unit": COMMODITY_UNITS[commodity_name],
            "converted_unit": CONVERTED_UNITS[commodity_name],
            "last_updated": format_updated_time(close_prices.index[-1]),
            "labels": [format_history_date(index) for index in close_prices.index],
            "prices_usd": prices_usd,
            "prices_inr": prices_inr,
            "usd_inr_rate_used": round(usd_inr_rate, 4),
            "period": period,
            "note": INVESTOR_NOTE,
        }
    )


def fetch_yfinance_history(yahoo_symbol, period):
    cache_key = (yahoo_symbol, period)
    cached_data = history_cache.get(cache_key)
    now = time.time()

    if cached_data and now - cached_data["timestamp"] < CACHE_TTL_SECONDS:
        return cached_data["history"]

    try:
        history = yf.Ticker(yahoo_symbol).history(period=period, interval="1d")
        history_cache[cache_key] = {"history": history, "timestamp": now}
        return history
    except Exception:
        if cached_data:
            return cached_data["history"]
        raise


def get_usd_inr_rate():
    now = time.time()
    cached_rate = usd_inr_cache["rate"]

    if cached_rate is not None and now - usd_inr_cache["timestamp"] < CACHE_TTL_SECONDS:
        return cached_rate

    try:
        response = requests.get(
            FRANKFURTER_URL,
            params={"base": "USD", "quotes": "INR"},
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list):
            for rate_data in data:
                if rate_data.get("quote") == "INR":
                    rate = float(rate_data["rate"])
                    usd_inr_cache.update({"rate": rate, "timestamp": now})
                    return rate
        rate = float(data["rates"]["INR"])
        usd_inr_cache.update({"rate": rate, "timestamp": now})
        return rate
    except (requests.RequestException, KeyError, TypeError, ValueError):
        if cached_rate is not None:
            return cached_rate
        return "Unable to fetch latest USD-INR rate from Frankfurter API right now."


def normalize_commodity_key(raw_name):
    cleaned_name = raw_name.strip().lower().replace("-", "_").replace(" ", "_")
    return cleaned_name if cleaned_name in YFINANCE_SYMBOLS else None


def convert_original_price_to_usd(commodity_key, original_price):
    if commodity_key in CENTS_BASED_COMMODITIES:
        return original_price / 100
    return original_price


def normalize_commodity_name(raw_name):
    cleaned_name = raw_name.strip().lower()
    for commodity_name in COMMODITY_SYMBOLS:
        if commodity_name.lower() == cleaned_name:
            return commodity_name
    return None


def format_chart_date(value):
    if hasattr(value, "strftime"):
        return value.strftime("%d %b")
    return str(value)


def format_history_date(value):
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value)


def format_updated_time(value):
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y")
    return str(value)


if __name__ == "__main__":
    app.run(debug=True)
