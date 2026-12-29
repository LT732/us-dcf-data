import json, datetime, yfinance as yf

TICKERS = ["NVDA","MSFT","GOOGL","AAPL","AMZN","META","AVGO","TSM","ASML","AMD","MU","TSLA","PLTR","ORCL","NFLX","LLY","V","COST"]
out = {"updatedAt": datetime.date.today().isoformat(), "macro": {}, "stocks": {}}

try:
    tnx = yf.Ticker("^TNX").history(period="5d")["Close"].iloc[-1]
    out["macro"]["us10y"] = round(float(tnx), 2)
except Exception:
    pass

for t in TICKERS:
    try:
        tk = yf.Ticker(t)
        info = tk.info or {}
        cf = tk.cashflow
        sbc = 0.0
        if cf is not None and "Stock Based Compensation" in cf.index:
            sbc = float(cf.loc["Stock Based Compensation"].iloc[0] or 0) / 1e9
        out["stocks"][t] = {
            "price": round(float(info.get("currentPrice") or info.get("regularMarketPrice") or 0), 2),
            "prevClose": round(float(info.get("previousClose") or 0), 2),
            "fcf": round(float(info.get("freeCashflow") or 0) / 1e9, 2),
            "revenue": round(float(info.get("totalRevenue") or 0) / 1e9, 2),
            "cash": round(float(info.get("totalCash") or 0) / 1e9, 2),
            "debt": round(float(info.get("totalDebt") or 0) / 1e9, 2),
            "shares": round(float(info.get("sharesOutstanding") or 0) / 1e9, 3),
            "beta": round(float(info.get("beta") or 1.1), 2),
            "sbc": round(sbc, 2)
        }
    except Exception as e:
        print("Skip", t, e)

with open("fundamentals.json", "w") as f:
    json.dump(out, f, indent=2)
