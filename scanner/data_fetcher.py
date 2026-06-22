"""
Stock Scanner Data Fetcher
Handles retrieval of historical price and volume data using yfinance.
"""

import logging
from typing import Dict, List, Optional
import pandas as pd
import yfinance as yf

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataFetcher:
    """Retrieves and packages historical market data for tickers."""

    def __init__(self, request_delay_sec: float = 0.1):
        """
        Args:
            request_delay_sec (float): Rate-limiting delay to prevent IP bans.
        """
        self.request_delay_sec = request_delay_sec

    def fetch_historical_data(self, ticker: str, period: str = "3mo", interval: str = "1d") -> Optional[pd.DataFrame]:
        """
        Fetch historical price and volume data for a single ticker.
        
        Args:
            ticker (str): The stock ticker (e.g., 'AAPL').
            period (str): The lookback period (e.g. '1mo', '3mo', '1y').
            interval (str): Data frequency ('1d', '1wk', '1mo').
            
        Returns:
            pd.DataFrame: DataFrame with columns [Open, High, Low, Close, Volume, Adj Close]
                          indexed by Date. Returns None if fetching fails.
        """
        try:
            logger.info(f"Downloading historical data for {ticker} ({period})...")
            # Create a Ticker object
            stock = yf.Ticker(ticker)
            df = stock.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data returned for ticker {ticker}.")
                return None
            
            # Basic validation of columns
            required_cols = ["Open", "High", "Low", "Close", "Volume"]
            for col in required_cols:
                if col not in df.columns:
                    logger.error(f"Missing required column '{col}' in yfinance output for {ticker}.")
                    return None
                    
            df.sort_index(ascending=True, inplace=True)
            return df

        except Exception as e:
            logger.error(f"Failed to fetch data for ticker '{ticker}': {e}")
            return None

    def fetch_batch_data(self, tickers: List[str], period: str = "3mo") -> Dict[str, pd.DataFrame]:
        """
        Fetches historical data for multiple tickers sequentially or in batch batches.
         sequential with error guards is robust and straightforward for data pipeline isolation.
        
        Args:
            tickers (List[str]): List of stock tickers.
            period (str): Historical lookback.
            
        Returns:
            Dict[str, pd.DataFrame]: Mapping of ticker symbols to their historical pandas DataFrame.
        """
        results = {}
        total = len(tickers)
        for idx, ticker in enumerate(tickers, start=1):
            logger.info(f"Progress: [{idx}/{total}]")
            df = self.fetch_historical_data(ticker, period=period)
            if df is not None:
                results[ticker] = df
        return results


if __name__ == "__main__":
    # Test fetcher functionality
    fetcher = DataFetcher()
    sample_data = fetcher.fetch_historical_data("AAPL", period="1mo")
    if sample_data is not None:
        print("\nApple Inc. (AAPL) Historical Sample:")
        print(sample_data.tail(5))
    else:
        print("Fetch test failed.")
