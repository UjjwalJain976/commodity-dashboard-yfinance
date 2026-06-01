# Commodity Futures Dashboard for Indian Investors

A Flask web app that uses `yfinance` for global commodity futures prices and the Frankfurter free exchange-rate API for current USD-INR conversion.

## Features

- Live commodity futures data from Yahoo Finance through `yfinance`
- Current USD-INR reference rate from the Frankfurter free exchange-rate API
- Commodity dropdown for Gold, Silver, Crude Oil, Natural Gas, Copper, Wheat, Corn, and Coffee
- Latest price cards, USD-INR conversion, Chart.js trend charts, and Indian investor insights
- No database and no paid API key

## Project Structure

```text
commodity-dashboard-yfinance/
|-- app.py
|-- requirements.txt
|-- README.md
|-- .gitignore
|-- templates/
|   `-- index.html
`-- static/
    |-- style.css
    `-- script.js
```

## Local Setup

```bash
pip install -r requirements.txt
python app.py
```

Open the app at:

```text
http://127.0.0.1:5000
```

## Render Deployment

Create the project as a **Web Service** on Render. Do not create it as a Static Site.

Build Command:

```bash
pip install -r requirements.txt
```

Start Command:

```bash
gunicorn app:app
```

No environment variables are needed because this project uses `yfinance` and a free exchange-rate API.

The Flask app object is named `app` in `app.py`.

Health check endpoint:

```text
/health
```

If the Render URL shows `Not Found`, check these settings:

- Service type must be `Web Service`
- Root Directory should be blank if these files are at the repository root
- Branch should match the branch you pushed, usually `main`
- Start Command must be `gunicorn app:app`
- Open the exact URL shown in the Render service dashboard

## Data Notes

This app uses Yahoo Finance futures symbols through `yfinance`, such as `GC=F`, `SI=F`, `CL=F`, and `NG=F`.

For USD-INR conversion, the app calls the Frankfurter endpoint:

```text
https://api.frankfurter.dev/v2/rates?base=USD&quotes=INR
```

Wheat, corn, and coffee futures from Yahoo Finance are quoted in US cents, so the app converts those values to USD before calculating INR.

Historical INR series use the current USD-INR reference rate for approximate conversion.

## Disclaimer

Data is for educational purposes only. This dashboard does not provide investment advice and does not show official Indian MCX, NCDEX, mandi, or retail prices.
