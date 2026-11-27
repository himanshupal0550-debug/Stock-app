import streamlit as st
import yfinance as yf
import plotly.graph_objects as go

st.set_page_config(page_title="Stock Analyzer", layout="wide")
st.title("📈 Stock Analyzer")
st.caption("US: AAPL, TSLA | India: RELIANCE.NS, TCS.NS (.NS = NSE, .BO = BSE)")

col1, col2 = st.columns([3, 1])
sym = col1.text_input("Stock symbol", "RELIANCE.NS").upper().strip()
period = col2.selectbox("Period", ["6mo", "1y", "2y", "5y"], index=1)


def rsi(close, n=14):
    d = close.diff()
    gain = d.clip(lower=0).rolling(n).mean()
    loss = (-d.clip(upper=0)).rolling(n).mean()
    return 100 - 100 / (1 + gain / loss)


@st.cache_data(ttl=300)
def load(symbol, per):
    t = yf.Ticker(symbol)
    df = t.history(period=per)
    if df.empty and "." not in symbol:
        symbol += ".NS"
        t = yf.Ticker(symbol)
        df = t.history(period=per)
    return symbol, df, t.info


if sym:
    sym, df, info = load(sym, period)
    if df.empty:
        st.error("Stock nahi mila. Symbol check karein (jaise TCS.NS ya AAPL).")
        st.stop()

    c = df["Close"]
    ma50, ma200 = c.rolling(50).mean(), c.rolling(200).mean()
    macd = c.ewm(span=12).mean() - c.ewm(span=26).mean()
    sig = macd.ewm(span=9).mean()
    r = rsi(c)
    price = c.iloc[-1]
    support = df["Low"].tail(60).min()
    resist = df["High"].tail(60).max()

    # Scoring
    score, reasons = 0, []
    if r.iloc[-1] < 30:
        score += 2; reasons.append(f"RSI {r.iloc[-1]:.0f}: oversold (sasta zone)")
    elif r.iloc[-1] > 70:
        score -= 2; reasons.append(f"RSI {r.iloc[-1]:.0f}: overbought (mehnga zone)")
    else:
        reasons.append(f"RSI {r.iloc[-1]:.0f}: neutral")
    if ma50.iloc[-1] > ma200.iloc[-1]:
        score += 1; reasons.append("50 DMA > 200 DMA: uptrend")
    elif ma200.notna().iloc[-1]:
        score -= 1; reasons.append("50 DMA < 200 DMA: downtrend")
    if macd.iloc[-1] > sig.iloc[-1]:
        score += 1; reasons.append("MACD bullish")
    else:
        score -= 1; reasons.append("MACD bearish")

    verdict = "BUY 🟢" if score >= 2 else "SELL 🔴" if score <= -2 else "HOLD 🟡"

    st.subheader(f"{info.get('longName', sym)} ({sym})")
    m = st.columns(4)
    m[0].metric("Price", f"{price:,.2f} {info.get('currency', '')}")
    m[1].metric("52W High / Low", f"{info.get('fiftyTwoWeekHigh', '-')} / {info.get('fiftyTwoWeekLow', '-')}")
    m[2].metric("P/E", f"{info.get('trailingPE', 0) or 0:.1f}")
    m[3].metric("Market Cap", f"{(info.get('marketCap', 0) or 0) / 1e9:,.1f}B")

    st.header(f"Signal: {verdict}")
    for x in reasons:
        st.write("•", x)
    st.info(
        f"💡 Buy zone: {support:,.2f} ke aas-paas (60-din ka support)\n\n"
        f"💡 Sell/Profit zone: {resist:,.2f} ke aas-paas (60-din ka resistance)"
    )

    fig = go.Figure(go.Candlestick(x=df.index, open=df["Open"], high=df["High"],
                                   low=df["Low"], close=c, name="Price"))
    fig.add_scatter(x=df.index, y=ma50, name="50 DMA")
    fig.add_scatter(x=df.index, y=ma200, name="200 DMA")
    fig.update_layout(height=450, xaxis_rangeslider_visible=False)
    st.plotly_chart(fig, use_container_width=True)

    st.caption("⚠️ Yeh sirf technical indicators par based idea hai, financial advice nahi. "
               "Invest karne se pehle apna research ya advisor se salah zaroor lein.")
