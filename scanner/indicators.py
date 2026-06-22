"""
Stock Scanner Technical Indicators Module
Provides standard, production-ready mathematical technical indicators.
Includes:
- Relative Strength Index (RSI) with Wilder's Smoothing
- Simple Moving Averages (SMA 20, SMA 50)
- Momentum (5-day rate of change)
- Volume Anomalies (Volume Ratio)
"""

import logging
from typing import Dict, Optional
import numpy as np
import pandas as pd

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """Calculates quantitative financial indicators on clean historical price data."""

    @staticmethod
    def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
        """
        Calculates the Relative Strength Index (RSI) using Welles Wilder's smoothing technique.
        
        Args:
            series (pd.Series): Stock closing prices.
            period (int): Lookback index for standard RSI (commonly 14).
            
        Returns:
            pd.Series: RSI values ranging from 0 to 100.
        """
        # Calculate daily price fluctuations
        delta = series.diff()

        # Isolate gains and losses
        gain = delta.clip(lower=0.0)
        loss = -delta.clip(upper=0.0)

        # Calculate initial standard simple moving averages
        avg_gain = gain.rolling(window=period, min_periods=period).mean()
        avg_loss = loss.rolling(window=period, min_periods=period).mean()

        # Welles Wilder's exponential moving average recursion update
        # Wilder SMMA: Smooth(t) = ((Smooth(t-1) * (N-1)) + Value(t)) / N
        for i in range(period, len(series)):
            if pd.isna(avg_gain.iloc[i-1]) or pd.isna(avg_loss.iloc[i-1]):
                continue
            
            # Update exponential gains and losses
            avg_gain.iloc[i] = (avg_gain.iloc[i-1] * (period - 1) + gain.iloc[i]) / period
            avg_loss.iloc[i] = (avg_loss.iloc[i-1] * (period - 1) + loss.iloc[i]) / period

        # Compute Relative Strength (RS) and RSI
        # Handle cases where avg_loss is 0 (infinite strength)
        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))
        
        # Guard against zero-gains and force 100.0 where division was infinity or close to it
        rsi = rsi.fillna(50.0)  # Neutral fill if undefined
        rsi.loc[avg_loss == 0] = 100.0
        rsi.loc[(avg_gain == 0) & (avg_loss == 0)] = 50.0

        return rsi

    def compute_all_indicators(self, df: pd.DataFrame) -> Optional[Dict[str, float]]:
        """
        Computes all indicators requested on a given stock's DataFrame.
        
        Required indicators:
        - Last available Close Price
        - RSI (14)
        - Moving Average 20 (SMA20)
        - Moving Average 50 (SMA50)
        - Momentum (5-day absolute/percentage price change)
        - Volume Ratio (Latest volume / 20-day average volume)
        
        Returns:
            Optional[Dict[str, float]]: Completed indicator mapping, or None if calculations are impossible.
        """
        if df is None or df.empty or len(df) < 50:
            logger.warning("Not enough trading sessions to compute 50-day moving averages and 14-day smoothed RSI.")
            return None

        try:
            # Create a localized working copy of relevant series
            close_prices = df["Close"].copy()
            volumes = df["Volume"].copy()
            
            # --- Moving Averages ---
            sma20_series = close_prices.rolling(window=20).mean()
            sma50_series = close_prices.rolling(window=50).mean()

            # --- RSI (14) ---
            rsi_series = self.calculate_rsi(close_prices, period=14)

            # --- 5-Day Momentum (Rate of Change) ---
            # Standard ROC formula: ((Close(t) - Close(t-5)) / Close(t-5)) * 100
            current_close = float(close_prices.iloc[-1])
            close_5_days_ago = float(close_prices.iloc[-6]) if len(close_prices) >= 6 else float(close_prices.iloc[0])
            
            momentum_5d = 0.0
            if close_5_days_ago > 0:
                momentum_5d = ((current_close - close_5_days_ago) / close_5_days_ago) * 100.0

            # --- Volume Anomaly / Volume Ratio ---
            # Ratio of today's volume vs trailing 20-day average trading volume
            latest_volume = float(volumes.iloc[-1])
            avg_volume_20d = float(volumes.tail(20).mean())
            
            volume_ratio = 1.0
            if avg_volume_20d > 0:
                volume_ratio = latest_volume / avg_volume_20d

            # Extract final metrics
            final_metrics = {
                "price": current_close,
                "RSI": float(rsi_series.iloc[-1]),
                "MA20": float(sma20_series.iloc[-1]) if not pd.isna(sma20_series.iloc[-1]) else 0.0,
                "MA50": float(sma50_series.iloc[-1]) if not pd.isna(sma50_series.iloc[-1]) else 0.0,
                "momentum": momentum_5d,
                "volume_ratio": volume_ratio
            }

            return final_metrics

        except Exception as e:
            logger.error(f"Error computing technical indicators: {e}")
            return None


if __name__ == "__main__":
    # Test indicators calculation using mock rising stock
    prices = [10.0 + (i * 0.2) + (np.sin(i) * 0.5) for i in range(100)]
    volumes = [1000000 + int(np.sin(i) * 300000) for i in range(100)]
    # Set high volume on last day to simulate volume ratio anomaly
    volumes[-1] = 2500000
    
    mock_df = pd.DataFrame({
        "Close": prices,
        "Volume": volumes
    })

    ti = TechnicalIndicators()
    metrics = ti.compute_all_indicators(mock_df)
    
    if metrics:
        print("\nCalculated Metrics:")
        for metric, val in metrics.items():
            print(f"  {metric}: {val:.4f}")
    else:
        print("Metrics calculation failed.")
