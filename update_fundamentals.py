import json
import math
import datetime
import yfinance as yf

TICKERS = [
    "NVDA", "MSFT", "GOOGL", "AAPL", "AMZN", "META", "AVGO", "TSM", "ASML",
    "AMD", "MU", "TSLA", "PLTR", "ORCL", "NFLX", "ANT" , "SPCX" ,
    "CRWD", "PANW", "NOW", "SNOW", "DDOG"
]
fx_cache = {}

def get_fx_rate(from_ccy: str, to_ccy: str = "USD") -> float:
    from_ccy = (from_ccy or "USD").upper()
    to_ccy = (to_ccy or "USD").upper()
    if from_ccy == to_ccy:
        return 1.0
    key = f"{from_ccy}->{to_ccy}"
    if key in fx_cache:
        return fx_cache[key]

    # ดึงอัตราแลกเปลี่ยนตรง เช่น TWDUSD=X, EURUSD=X
    try:
        hist = yf.Ticker(f"{from_ccy}{to_ccy}=X").history(period="5d")
        if not hist.empty:
            rate = float(hist["Close"].dropna().iloc[-1])
            if rate > 0:
                fx_cache[key] = rate
                return rate
    except Exception:
        pass

    # สำรอง: ดึงคู่กลับแล้วหาร 1 เช่น 1 / USDTWD=X
    try:
        hist = yf.Ticker(f"{to_ccy}{from_ccy}=X").history(period="5d")
        if not hist.empty:
            inv = float(hist["Close"].dropna().iloc[-1])
            if inv > 0:
                rate = 1.0 / inv
                fx_cache[key] = rate
                return rate
    except Exception:
        pass

    print(f"Warning: FX rate not found for {key}, using 1.0")
    return 1.0

def is_valid_num(val) -> bool:
    return val is not None and not (isinstance(val, float) and math.isnan(val))

out = {"updatedAt": datetime.date.today().isoformat(), "macro": {}, "stocks": {}}

try:
    tnx = yf.Ticker("^TNX").history(period="5d")["Close"].dropna().iloc[-1]
    out["macro"]["us10y"] = round(float(tnx), 2)
except Exception as e:
    print("Skip ^TNX:", e)

for t in TICKERS:
    try:
        tk = yf.Ticker(t)
        info = tk.info or {}

        trade_ccy = (info.get("currency") or "USD").upper()
        fin_ccy = (info.get("financialCurrency") or trade_ccy).upper()
        fx = get_fx_rate(fin_ccy, trade_ccy)

        price = float(info.get("currentPrice") or info.get("regularMarketPrice") or 0)
        prev_close = float(info.get("previousClose") or price)
        mcap = float(info.get("marketCap") or 0)

        # คำนวณจำนวนหุ้นจาก marketCap / price เพื่อให้ตรงหน่วย ADR เสมอ
        if mcap > 0 and price > 0:
            shares_b = (mcap / price) / 1e9
        else:
            shares_b = float(info.get("sharesOutstanding") or 0) / 1e9

        fcf_raw = info.get("freeCashflow")
        cf = tk.cashflow
        if not is_valid_num(fcf_raw) and cf is not None and not cf.empty:
            if "Free Cash Flow" in cf.index:
                s = cf.loc["Free Cash Flow"].dropna()
                if not s.empty:
                    fcf_raw = float(s.iloc[0])
            elif "Operating Cash Flow" in cf.index and "Capital Expenditure" in cf.index:
                ocf = cf.loc["Operating Cash Flow"].dropna()
                capex = cf.loc["Capital Expenditure"].dropna()
                if not ocf.empty and not capex.empty:
                    fcf_raw = float(ocf.iloc[0]) + float(capex.iloc[0])

        sbc_raw = 0.0
        if cf is not None and not cf.empty and "Stock Based Compensation" in cf.index:
            s = cf.loc["Stock Based Compensation"].dropna()
            if not s.empty:
                sbc_raw = float(s.iloc[0])

        out["stocks"][t] = {
            "price": round(price, 2),
            "prevClose": round(prev_close, 2),
            "fcf": round((float(fcf_raw or 0) * fx) / 1e9, 2),
            "revenue": round((float(info.get("totalRevenue") or 0) * fx) / 1e9, 2),
            "cash": round((float(info.get("totalCash") or 0) * fx) / 1e9, 2),
            "debt": round((float(info.get("totalDebt") or 0) * fx) / 1e9, 2),
            "shares": round(shares_b, 3),
            "beta": round(float(info.get("beta") or 1.1), 2),
            "sbc": round((sbc_raw * fx) / 1e9, 2),
            "finCurrency": fin_ccy,
            "fxToTradeCcy": round(fx, 6)
        }
        print(f"OK {t}: {fin_ccy}->{trade_ccy} (fx={fx:.5f}), FCF=${out['stocks'][t]['fcf']}B")
    except Exception as e:
        print("Skip", t, e)

with open("fundamentals.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
