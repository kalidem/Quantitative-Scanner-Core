"""
Stock Scanner Orchestrator (main.py)
Orchestrates the quantitative stock scanning pipeline:
1. Fetch S&P 500 Tickers dynamically
2. Fetch historical price & volume data via yfinance
3. Filter stocks using absolute hurdles: minimum price, volume, and liquidity
4. Calculate technical indicators (RSI, MA20, MA50, 5d momentum, volume ratio)
5. Save results to a structured output format
"""

import json
import logging
import os
from typing import Dict, List, Any
import pandas as pd

# Import modular pipeline steps
from universe_loader import UniverseLoader
from data_fetcher import DataFetcher
from filtering import QuantitativeFilter
from indicators import TechnicalIndicators

# Setup system logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class StockScannerPipeline:
    """Orchestrator class for the stock market scanner pipeline."""

    def __init__(
        self,
        min_price: float = 5.0,
        min_avg_volume: int = 500000,
        min_dollar_volume: float = 5000000.0,
        limit_symbols: int = 40  # Limits count of scan for light dev runtimes
    ):
        self.loader = UniverseLoader(use_backup=True)
        self.fetcher = DataFetcher()
        self.q_filter = QuantitativeFilter(
            min_price=min_price,
            min_avg_volume=min_avg_volume,
            min_dollar_volume=min_dollar_volume
        )
        self.indicators = TechnicalIndicators()
        self.limit_symbols = limit_symbols

    def run_scanner(self) -> List[Dict[str, Any]]:
        """
        Runs the complete scanning pipeline.
        
        Returns:
            List[Dict[str, Any]]: List of structured dictionary summaries of passing stocks.
        """
        logger.info("Initializing Stock Market Scanner pipeline...")
        
        # 1. Fetch Universe
        tickers = self.loader.fetch_sp500_tickers()
        
        # Slice tickers for demo if limit exists
        if self.limit_symbols and len(tickers) > self.limit_symbols:
            logger.info(f"Limiting scan list to first {self.limit_symbols} symbols for efficiency.")
            tickers = tickers[:self.limit_symbols]

        logger.info(f"Scanning target stock universe: {tickers}")
        qualified_leads: List[Dict[str, Any]] = []

        # 2. Iterate and Fetch-Filter-Analyse
        for ticker in tickers:
            try:
                # Fetch historical price data (request at least 3 months to support 50-day SMA computations safely)
                historical_df = self.fetcher.fetch_historical_data(ticker, period="3mo")
                
                if historical_df is None or historical_df.empty:
                    logger.warning(f"Skipping {ticker}: No historical data downloaded.")
                    continue

                # Apply Quantitative Filtering
                passed, filter_metrics = self.q_filter.evaluate_stock(ticker, historical_df)
                
                if not passed:
                    logger.info(f"Ticker {ticker} did not pass quantitative filters: {filter_metrics}")
                    continue

                logger.info(f"Ticker {ticker} PASSED initial filters. Computing indicators...")

                # Calculate Technical Indicators
                tech_metrics = self.indicators.compute_all_indicators(historical_df)
                
                if not tech_metrics:
                    logger.warning(f"Could not compute technical indicators for {ticker}.")
                    continue

                # Compile structured output summary
                stock_summary = {
                    "ticker": ticker,
                    "price": round(tech_metrics["price"], 2),
                    "RSI": round(tech_metrics["RSI"], 2),
                    "MA20": round(tech_metrics["MA20"], 2),
                    "MA50": round(tech_metrics["MA50"], 2),
                    "momentum": round(tech_metrics["momentum"], 2),
                    "volume_ratio": round(tech_metrics["volume_ratio"], 4)
                }
                
                qualified_leads.append(stock_summary)
                logger.info(f"QUALIFIED STOCK COMMITTED: {stock_summary}")

            except Exception as e:
                logger.error(f"Error processing pipeline for ticker {ticker}: {e}", exc_info=True)
                continue

        # Sort the results by 5-day momentum descending as top opportunities
        qualified_leads = sorted(qualified_leads, key=lambda x: x["momentum"], reverse=True)
        
        logger.info(f"Scan complete. Found {len(qualified_leads)} qualified technical setups.")
        return qualified_leads

    def export_results(self, results: List[Dict[str, Any]], filename: str = "scanner_results.json"):
        """Exports the structured scan outputs to disk in pretty-printed JSON."""
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            logger.info(f"Successfully exported {len(results)} records to {filepath}")
        except Exception as e:
            logger.error(f"Fails to write JSON output: {e}")


if __name__ == "__main__":
    # Test execution of scanner
    scanner = StockScannerPipeline(
        min_price=10.0,
        min_avg_volume=200000,
        min_dollar_volume=2000000.0,
        limit_symbols=15  # Fast mock test sweep
    )
    results = scanner.run_scanner()
    scanner.export_results(results)
    
    print("\n--- QUALIFIED QUANT SCANNER RESULTS ---")
    print(json.dumps(results, indent=2))
