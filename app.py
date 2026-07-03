import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
from datetime import timedelta

# Set page config
st.set_page_config(
    page_title="Apex Stock Market Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling
st.markdown("""
    <style>
    .main {
        background-color: #0b0b0f;
        color: #e6e6fa;
    }
    div[data-testid="metric-container"] {
        background-color: rgba(22, 22, 33, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
    }
    div[data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 6px;
        color: #8c8c9e;
        padding: 8px 16px;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        border-color: #6c5ce7;
        color: #fff;
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(108, 92, 231, 0.15) !important;
        border-color: #6c5ce7 !important;
        color: #a29bfe !important;
    }
    </style>
""", unsafe_allow_html=True)

# Lexicon-based Sentiment Scoring for Stock News
def calculate_sentiment(title):
    POSITIVE_WORDS = {
        'up', 'rise', 'growth', 'gain', 'jump', 'surge', 'soar', 'rally', 'beat', 
        'outperform', 'upgrade', 'positive', 'bullish', 'high', 'profit', 'expand', 
        'success', 'strong', 'momentum', 'highest', 'record'
    }
    NEGATIVE_WORDS = {
        'down', 'fall', 'drop', 'loss', 'decline', 'plunge', 'sink', 'slip', 'miss', 
        'underperform', 'downgrade', 'negative', 'bearish', 'low', 'deficit', 'shrink', 
        'fail', 'weak', 'plummets', 'slumps', 'trouble'
    }
    words = title.lower().split()
    pos_count = sum(1 for w in words if any(p in w for p in POSITIVE_WORDS))
    neg_count = sum(1 for w in words if any(n in w for n in NEGATIVE_WORDS))
    
    if pos_count > neg_count:
        return "Positive", "🟢"
    elif neg_count > pos_count:
        return "Negative", "🔴"
    else:
        return "Neutral", "⚪"

# Technical Indicators Calculations (Pandas)
def add_technical_indicators(df):
    # Simple Moving Averages
    df['SMA_20'] = df['Close'].rolling(window=20).mean()
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    
    # Exponential Moving Averages
    df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
    
    # Relative Strength Index (RSI-14)
    delta = df['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=13, adjust=False).mean()
    avg_loss = loss.ewm(com=13, adjust=False).mean()
    rs = avg_gain / avg_loss
    df['RSI_14'] = 100 - (100 / (1 + rs))
    
    # MACD Calculation
    ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
    ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema_12 - ema_26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
    
    return df

# Main Title & Description
st.title("📈 Apex Real-Time Stock Market Dashboard")
st.markdown("Monitor historical stock trends, calculate technical analysis indicators, check financials, compare tickers, and analyze news sentiment.")

# Sidebar Configuration
st.sidebar.header("🎯 Dashboard Settings")
ticker = st.sidebar.text_input("Enter Stock Ticker (e.g., AAPL, GOOGL, TSLA, BTC-USD):", "AAPL").upper().strip()

# Date Selectors
today = datetime.date.today()
default_start = today - timedelta(days=365)
start_date = st.sidebar.date_input("Start Date:", default_start)
end_date = st.sidebar.date_input("End Date:", today)

# Interval selector
interval = st.sidebar.selectbox("Data Interval:", ["1d", "1wk", "1mo", "1h", "15m"])

# Validations
if start_date >= end_date:
    st.error("Error: Start Date must be earlier than End Date.")
else:
    # Fetch Data
    with st.spinner(f"Loading data for {ticker}..."):
        ticker_obj = yf.Ticker(ticker)
        
        # Download historical data
        hist_df = ticker_obj.history(start=start_date, end=end_date, interval=interval)
        
        # Fetch company metadata
        try:
            info = ticker_obj.info
            company_name = info.get('longName', ticker)
            sector = info.get('sector', 'N/A')
            industry = info.get('industry', 'N/A')
            business_summary = info.get('longBusinessSummary', 'No description available.')
        except Exception:
            info = {}
            company_name = ticker
            sector = "N/A"
            industry = "N/A"
            business_summary = "Could not fetch company metadata."

    if hist_df.empty:
        st.warning(f"No historical data found for '{ticker}'. Please verify the symbol and date ranges.")
    else:
        # Calculate technical stats
        hist_df = add_technical_indicators(hist_df)
        
        # Header Metrics
        latest_row = hist_df.iloc[-1]
        prev_row = hist_df.iloc[-2] if len(hist_df) > 1 else latest_row
        
        latest_price = latest_row['Close']
        price_diff = latest_price - prev_row['Close']
        pct_change = (price_diff / prev_row['Close']) * 100 if prev_row['Close'] != 0 else 0.0
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric(
            label=f"{company_name} Price",
            value=f"${latest_price:,.2f}",
            delta=f"${price_diff:+.2f} ({pct_change:+.2f}%)"
        )
        col2.metric(label="24h High", value=f"${latest_row['High']:,.2f}")
        col3.metric(label="24h Low", value=f"${latest_row['Low']:,.2f}")
        col4.metric(label="Volume", value=f"{latest_row['Volume']:,}")
        
        st.write("---")
        
        # Create Tabs
        tab_chart, tab_tech, tab_profile, tab_compare, tab_news = st.tabs([
            "📊 Interactive Charts", 
            "📈 Technical Indicators", 
            "🏢 Company Profile & Financials", 
            "⚔️ Stock Comparison", 
            "📰 Market News & Sentiment"
        ])
        
        # TAB 1: Main Charts (Candlestick / Line)
        with tab_chart:
            chart_type = st.radio("Chart Visualization Style:", ["Candlestick", "Line Chart"], horizontal=True)
            show_volume = st.checkbox("Show Volume Overlay", value=True)
            
            # MA overlays
            st.markdown("##### Moving Average Overlays")
            col_ma1, col_ma2, col_ma3 = st.columns(3)
            use_sma20 = col_ma1.checkbox("Simple Moving Average (20 days)")
            use_sma50 = col_ma2.checkbox("Simple Moving Average (50 days)")
            use_ema20 = col_ma3.checkbox("Exponential Moving Average (20 days)")
            
            fig = go.Figure()
            
            if chart_type == "Candlestick":
                fig.add_trace(go.Candlestick(
                    x=hist_df.index,
                    open=hist_df['Open'],
                    high=hist_df['High'],
                    low=hist_df['Low'],
                    close=hist_df['Close'],
                    name="Candlesticks"
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=hist_df.index,
                    y=hist_df['Close'],
                    mode='lines',
                    line=dict(color='#6c5ce7', width=2),
                    name="Close Price"
                ))
                
            # Add Moving Averages
            if use_sma20:
                fig.add_trace(go.Scatter(x=hist_df.index, y=hist_df['SMA_20'], mode='lines', name='SMA 20', line=dict(color='#ffeaa7', width=1.5)))
            if use_sma50:
                fig.add_trace(go.Scatter(x=hist_df.index, y=hist_df['SMA_50'], mode='lines', name='SMA 50', line=dict(color='#ff7675', width=1.5)))
            if use_ema20:
                fig.add_trace(go.Scatter(x=hist_df.index, y=hist_df['EMA_20'], mode='lines', name='EMA 20', line=dict(color='#55efc4', width=1.5)))
                
            # Add Volume on a secondary Y-axis or custom subplot (Let's make a subplot or handle it gracefully)
            fig.update_layout(
                title=f"{company_name} Historical Chart ({interval})",
                yaxis_title="Stock Price ($)",
                xaxis_title="Timeline",
                template="plotly_dark",
                height=500,
                xaxis_rangeslider_visible=False,
                margin=dict(l=40, r=40, t=60, b=40)
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Separate Volume Chart if enabled
            if show_volume:
                vol_fig = go.Figure()
                # Color code volume bars based on close price direction
                colors = ['#00b894' if hist_df['Close'].iloc[i] >= hist_df['Open'].iloc[i] else '#d63031' for i in range(len(hist_df))]
                vol_fig.add_trace(go.Bar(
                    x=hist_df.index,
                    y=hist_df['Volume'],
                    marker_color=colors,
                    name="Volume"
                ))
                vol_fig.update_layout(
                    title="Trading Volume",
                    yaxis_title="Shares Traded",
                    template="plotly_dark",
                    height=200,
                    margin=dict(l=40, r=40, t=40, b=30)
                )
                st.plotly_chart(vol_fig, use_container_width=True)
                
            # Download CSV
            csv_data = hist_df.to_csv()
            st.download_button(
                label="📥 Export Historical Price Data as CSV",
                data=csv_data,
                file_name=f"{ticker}_data.csv",
                mime="text/csv"
            )
            
        # TAB 2: Technical Indicators
        with tab_tech:
            st.markdown("### Technical Analysis Indicators")
            
            # RSI Chart
            rsi_fig = go.Figure()
            rsi_fig.add_trace(go.Scatter(
                x=hist_df.index, y=hist_df['RSI_14'],
                line=dict(color='#e17055', width=2),
                name="RSI (14)"
            ))
            # Boundaries
            rsi_fig.add_hline(y=70, line_dash="dash", line_color="#d63031", annotation_text="Overbought (70)")
            rsi_fig.add_hline(y=30, line_dash="dash", line_color="#00b894", annotation_text="Oversold (30)")
            
            rsi_fig.update_layout(
                title="Relative Strength Index (RSI)",
                yaxis=dict(range=[0, 100]),
                yaxis_title="RSI Value",
                template="plotly_dark",
                height=250,
                margin=dict(l=40, r=40, t=50, b=30)
            )
            st.plotly_chart(rsi_fig, use_container_width=True)
            
            # MACD Chart
            macd_fig = go.Figure()
            macd_fig.add_trace(go.Scatter(
                x=hist_df.index, y=hist_df['MACD'],
                line=dict(color='#0984e3', width=1.5), name="MACD"
            ))
            macd_fig.add_trace(go.Scatter(
                x=hist_df.index, y=hist_df['MACD_Signal'],
                line=dict(color='#fdcb6e', width=1.5), name="Signal Line"
            ))
            # Histogram
            hist_colors = ['#00b894' if val >= 0 else '#d63031' for val in hist_df['MACD_Hist']]
            macd_fig.add_trace(go.Bar(
                x=hist_df.index, y=hist_df['MACD_Hist'],
                marker_color=hist_colors, name="MACD Histogram"
            ))
            
            macd_fig.update_layout(
                title="Moving Average Convergence Divergence (MACD)",
                template="plotly_dark",
                height=300,
                margin=dict(l=40, r=40, t=50, b=30)
            )
            st.plotly_chart(macd_fig, use_container_width=True)
            
        # TAB 3: Company Profile & Financials
        with tab_profile:
            st.subheader(f"🏢 {company_name}")
            col_p1, col_p2 = st.columns(2)
            col_p1.markdown(f"**Sector:** {sector}")
            col_p2.markdown(f"**Industry:** {industry}")
            st.markdown(f"**Business Summary:**\n{business_summary}")
            
            st.write("---")
            st.subheader("📊 Key Financial Metrics")
            
            # Fetch and list typical financial data points
            f_col1, f_col2, f_col3, f_col4 = st.columns(4)
            
            m_cap = info.get('marketCap', None)
            m_cap_str = f"${m_cap:,.0f}" if m_cap else "N/A"
            f_col1.metric("Market Cap", m_cap_str)
            
            pe_ratio = info.get('trailingPE', None)
            pe_str = f"{pe_ratio:.2f}" if pe_ratio else "N/A"
            f_col2.metric("Trailing P/E Ratio", pe_str)
            
            div_yield = info.get('dividendYield', None)
            div_str = f"{div_yield * 100:.2f}%" if div_yield else "N/A"
            f_col3.metric("Dividend Yield", div_str)
            
            beta = info.get('beta', None)
            beta_str = f"{beta:.2f}" if beta else "N/A"
            f_col4.metric("Beta (Volatility)", beta_str)
            
        # TAB 4: Stock Comparison
        with tab_compare:
            st.subheader("⚔️ Benchmarking and Comparisons")
            comparison_tickers = st.text_input(
                "Enter tickers to compare (comma separated, e.g., MSFT, GOOGL, TSLA):", 
                "MSFT, GOOGL"
            )
            
            compare_list = [t.strip().upper() for t in comparison_tickers.split(",") if t.strip()]
            all_tickers = [ticker] + compare_list
            
            # Fetch historical closes and normalize (starting at 100%)
            st.write("Normalized Percentage Growth (Base = 100% at Start Date)")
            
            comp_fig = go.Figure()
            
            for symbol in all_tickers:
                try:
                    c_df = yf.download(symbol, start=start_date, end=end_date, interval='1d')
                    if not c_df.empty:
                        # Extract Close price
                        closes = c_df['Close']
                        # Normalize to 100 at the first available point
                        normalized_close = (closes / closes.iloc[0]) * 100
                        
                        comp_fig.add_trace(go.Scatter(
                            x=normalized_close.index,
                            y=normalized_close,
                            mode='lines',
                            name=symbol
                        ))
                except Exception as e:
                    st.write(f"Could not load data for comparison ticker '{symbol}': {e}")
            
            comp_fig.update_layout(
                title=f"Relative Performance: {' vs '.join(all_tickers)}",
                yaxis_title="Normalized Price (%)",
                xaxis_title="Timeline",
                template="plotly_dark",
                height=450,
                margin=dict(l=40, r=40, t=50, b=30)
            )
            st.plotly_chart(comp_fig, use_container_width=True)
            
        # TAB 5: News & Sentiment
        with tab_news:
            st.subheader(f"📰 Recent News for {company_name}")
            
            try:
                news_list = ticker_obj.news
            except Exception:
                news_list = []
                
            if not news_list:
                st.info("No recent news articles found for this ticker.")
            else:
                for idx, article in enumerate(news_list[:12]):
                    title = article.get('title', 'N/A')
                    publisher = article.get('publisher', 'N/A')
                    link = article.get('link', '#')
                    
                    # Sentiment Analysis
                    sentiment, emoji = calculate_sentiment(title)
                    
                    # Layout
                    with st.container():
                        sc1, sc2 = st.columns([4, 1])
                        with sc1:
                            st.markdown(f"**[{title}]({link})**")
                            st.caption(f"Source: {publisher}")
                        with sc2:
                            st.markdown(f"Sentiment: **{sentiment}** {emoji}")
                        st.write("---")
