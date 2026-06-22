"""
Stock Scanner Filtering Module
Applies quantitative filters to isolate liquid and tradeable assets.
Filters applied:
1. Minimum absolute price threshold (default > $5)
2. Minimum average daily trading volume
3. Dollar volume liquidity constraint (average daily volume * typical price)
"""

import logging
from typing import Dict, Tuple
import pandas as pd

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class QuantitativeFilter:
    """Filters stocks based on price, trading volume, and liquidity criteria."""

    def __init__(
        self,
        min_price: float = 5.0,
        min_avg_volume: int = 500000,
        min_dollar_volume: float = 5000000.0,
        volume_lookback_days: int = 20
    ):
        """
        Configure quantitative filtering parameters.
        
        Args:
            min_price (float): The minimum absolute stock price.
            min_avg_volume (int): Minimum average daily share volume.
            min_dollar_volume (float): Minimum average daily dollar value traded (Price * Volume).
            volume_lookback_days (int): Lookback period for calculating volume averages (default: 20 Trading Days).
        """
        self.min_price = min_price
        self.min_avg_volume = min_avg_volume
        self.min_dollar_volume = min_dollar_volume
        self.volume_lookback_days = volume_lookback_days

    def evaluate_stock(self, ticker: str, df: pd.DataFrame) -> Tuple[bool, Dict[str, any]]:
        """
        Evaluate if a single stock meets all filtering constraints.
        
        Args:
            ticker (str): The stock ticker symbol.
            df (pd.DataFrame): Historical price and volume data. Must contain 'Close' and 'Volume'.
            
        Returns:
            Tuple[bool, Dict[str, any]]: (passed, metrics)
                - passed (bool): True if stock satisfies all criteria, False otherwise.
                - metrics (dict): Dictionary of key quantitative properties calculated during filtering.
        """
        if df is None or df.empty or len(df) < self.volume_lookback_days:
            return False, {"reason": f"Insufficient daily data points (needs >= {self.volume_lookback_days} sessions)"}

        try:
            # 1. Grab current price (last item in dataframe)
            current_price = float(df["Close"].iloc[-1])
            
            # Check price threshold
            price_pass = current_price >= self.min_price

            # 2. Extract recent volume series
            recent_volume = df["Volume"].tail(self.volume_lookback_days)
            avg_volume = float(recent_volume.mean())
            
            # Check volume threshold
            volume_pass = avg_volume >= self.min_avg_volume

            # 3. Liquidity calculation (Daily Dollar Volume: Close * Volume)
            # Calculated daily and averaged over the past N periods
            daily_dollar_volume = df["Close"].tail(self.volume_lookback_days) * df["Volume"].tail(self.volume_lookback_days)
            avg_dollar_volume = float(daily_dollar_volume.mean())
            
            # Check liquidity threshold
            liquidity_pass = avg_dollar_volume >= self.min_dollar_volume

            metrics = {
                "current_price": current_price,
                "avg_daily_volume": avg_volume,
                "avg_daily_dollar_volume": avg_dollar_volume,
                "passes_price": price_pass,
                "passes_volume": volume_pass,
                "passes_liquidity": liquidity_pass
            }

            passed_all = price_pass and volume_pass and liquidity_pass
            metrics["passed_filters"] = passed_all

            return passed_all, metrics

        except Exception as e:
            logger.error(f"Error performing filtering evaluation on {ticker}: {e}")
            return False, {"reason": f"Calculation error: {str(e)}"}


if __name__ == "__main__":
    # Test quantitative filtering logic with dummy data
    import numpy as np
    
    dates = pd.date_range(start="2026-05-01", periods=30)
    # Create mock series: price around $8, volume around 600k
    mock_close = np.linspace(7.5, 8.5, 30)
    mock_volume = np.random.randint(450000, 750000, 30)
    
    mock_df = pd.DataFrame({
        "Open": mock_close - 0.1,
        "High": mock_close + 0.2,
        "Low": mock_close - 0.2,
        "Close": mock_close,
        "Volume": mock_volume
    }, index=dates)

    q_filter = QuantitativeFilter(min_price=6.0, min_avg_volume=500000, min_dollar_volume=3000000)
    passed, stats = q_filter.evaluate_stock("MOCK", mock_df)
    print(f"Filter passed? {passed}")
    print("Metrics:")
    for key, val in stats.items():
        print(f"  {key}: {val}")
