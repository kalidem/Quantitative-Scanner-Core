"""
Stock Scanner Universe Loader
Provides dynamic S&P 500 ticker fetching with error handling and local fallbacks.
"""

import logging
import re
from typing import List
import requests

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class UniverseLoader:
    """Handles fetching and validation of stock universes (e.g., S&P 500)."""

    WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

    # Robust local fallback list of major S&P 500 tickers in case of connectivity errors
    FALLBACK_TICKERS = [
        "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "BRK.B", "LLY", "AVGO", "JPM",
        "TSLA", "UNH", "V", "XOM", "MA", "HD", "PG", "COST", "JNJ", "AMD",
        "NFLX", "MRK", "ORCL", "ADBE", "CVX", "CRM", "KO", "PEP", "BAC", "TMO",
        "WMT", "ACN", "DIS", "CSCO", "MCD", "ABT", "LIN", "INTC", "CMG", "QCOM"
    ]

    def __init__(self, use_backup: bool = True):
        self.use_backup = use_backup

    def fetch_sp500_tickers(self) -> List[str]:
        """
        Dynamically fetches the current S&P 500 tickers from Wikipedia.
        Handles formatting differences (e.g., '.' instead of '-' for tickers like BRK.B).
        
        Returns:
            List[str]: Clean list of tickers.
        """
        try:
            logger.info("Fetching S&P 500 tickers from Wikipedia...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(self.WIKIPEDIA_URL, headers=headers, timeout=15)
            response.raise_for_status()

            # Parse tickers using regex on table cells to avoid heavy BeautifulSoup dependencies
            # Tickers are in format: <td><a rel="nofollow" class="external text" href=".../quote?symbol=MMM">MMM</a></td>
            # or simply <a href="/wiki/Ticker_symbol" ...>TICKER</a>
            # The tickers are contained in the first table class="wikitable sortable"
            
            html_content = response.text
            # Find the primary table
            table_match = re.search(r'<table[^>]*id="constituents"[^>]*>(.*?)</table>', html_content, re.DOTALL)
            if not table_match:
                # Secondary selector in case ID changes
                table_match = re.search(r'<table class="wikitable sortable"[^>]*>(.*?)</table>', html_content, re.DOTALL)

            if not table_match:
                raise ValueError("Could not find S&P 500 table in Wikipedia content.")

            table_html = table_match.group(1)
            
            # Find all rows in tbody
            rows = re.findall(r'<tr>(.*?)</tr>', table_html, re.DOTALL)
            tickers = []
            
            for row in rows[1:]:  # Skip header row
                cells = re.findall(r'<td>(.*?)</td>', row, re.DOTALL)
                if cells:
                    # The symbol is in the first cell, usually inside an <a> tag
                    symbol_cell = cells[0]
                    symbol_match = re.search(r'<a[^>]*>([^<]+)</a>', symbol_cell)
                    symbol = symbol_match.group(1).strip() if symbol_match else symbol_cell.strip()
                    
                    # Clean symbol formatting (Wikipedia uses BF.B, BRK.B - Yahoo Finance compatible is BF-B, BRK-B)
                    symbol = symbol.replace('.', '-')
                    symbol = re.sub(r'\s+', '', symbol) # Remove any whitespaces
                    
                    if symbol and re.match(r'^[A-Z0-9\-]+$', symbol):
                        tickers.append(symbol)

            if not tickers:
                raise ValueError("Parsed ticker list is empty.")

            logger.info(f"Successfully fetched {len(tickers)} S&P 500 tickers dynamically.")
            return sorted(list(set(tickers)))

        except Exception as e:
            logger.error(f"Error fetching S&P 500 tickers: {e}")
            if self.use_backup:
                logger.warning(f"Falling back to local S&P 500 primary tickers ({len(self.FALLBACK_TICKERS)} tickers).")
                return self.FALLBACK_TICKERS
            else:
                raise e


if __name__ == "__main__":
    # Test loader functionality
    loader = UniverseLoader(use_backup=True)
    tickers = loader.fetch_sp500_tickers()
    print(f"Sample tickers (Total {len(tickers)}): {tickers[:15]}")
