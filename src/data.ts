/**
 * Stock Scanner TS Data & Simulation Hub
 * Contains S&P 500 representative lists, simulation functions, and Python file sources.
 */

export interface StockConfig {
  ticker: string;
  name: string;
  sector: string;
  initialPrice: number;
  initialVolume: number;
  behavior: "breakout" | "oversold" | "golden_cross" | "illiquid" | "cheap" | "momentum" | "normal";
}

// 25 representative S&P 500 stocks across multiple industries
export const INSTALLED_STOCK_UNIVERSE: StockConfig[] = [
  { ticker: "AAPL", name: "Apple Inc.", sector: "Information Technology", initialPrice: 175.50, initialVolume: 52000000, behavior: "normal" },
  { ticker: "MSFT", name: "Microsoft Corp.", sector: "Information Technology", initialPrice: 415.20, initialVolume: 22000000, behavior: "golden_cross" },
  { ticker: "NVDA", name: "NVIDIA Corp.", sector: "Information Technology", initialPrice: 875.10, initialVolume: 41000000, behavior: "breakout" },
  { ticker: "AMZN", name: "Amazon.com Inc.", sector: "Consumer Discretionary", initialPrice: 178.40, initialVolume: 31000000, behavior: "momentum" },
  { ticker: "TSLA", name: "Tesla Inc.", sector: "Consumer Discretionary", initialPrice: 165.20, initialVolume: 85000000, behavior: "oversold" },
  { ticker: "META", name: "Meta Platforms", sector: "Communication Services", initialPrice: 495.80, initialVolume: 18000000, behavior: "normal" },
  { ticker: "JPM", name: "JPMorgan Chase & Co.", sector: "Financials", initialPrice: 195.40, initialVolume: 10500000, behavior: "normal" },
  { ticker: "LLY", name: "Eli Lilly & Co.", sector: "Healthcare", initialPrice: 755.00, initialVolume: 3200000, behavior: "momentum" },
  { ticker: "AVGO", name: "Broadcom Inc.", sector: "Information Technology", initialPrice: 1350.00, initialVolume: 2100000, behavior: "golden_cross" },
  { ticker: "JNJ", name: "Johnson & Johnson", sector: "Healthcare", initialPrice: 155.30, initialVolume: 7200000, behavior: "normal" },
  { ticker: "WMT", name: "Walmart Inc.", sector: "Consumer Staples", initialPrice: 60.15, initialVolume: 15000000, behavior: "normal" },
  { ticker: "KO", name: "Coca-Cola Co.", sector: "Consumer Staples", initialPrice: 62.40, initialVolume: 11000000, behavior: "normal" },
  { ticker: "AMD", name: "Advanced Micro Devices", sector: "Information Technology", initialPrice: 170.50, initialVolume: 64000000, behavior: "breakout" },
  { ticker: "XOM", name: "Exxon Mobil Corp.", sector: "Energy", initialPrice: 118.20, initialVolume: 14000000, behavior: "normal" },
  { ticker: "NFLX", name: "Netflix Inc.", sector: "Communication Services", initialPrice: 610.50, initialVolume: 4200000, behavior: "normal" },
  { ticker: "SBUX", name: "Starbucks Corp.", sector: "Consumer Discretionary", initialPrice: 89.40, initialVolume: 6100000, behavior: "oversold" },
  { ticker: "BAC", name: "Bank of America", sector: "Financials", initialPrice: 38.10, initialVolume: 38000000, behavior: "normal" },
  { ticker: "INTC", name: "Intel Corp.", sector: "Information Technology", initialPrice: 32.50, initialVolume: 35000000, behavior: "oversold" },
  { ticker: "PFE", name: "Pfizer Inc.", sector: "Healthcare", initialPrice: 28.20, initialVolume: 25000000, behavior: "cheap" },
  { ticker: "CVX", name: "Chevron Corp.", sector: "Energy", initialPrice: 156.40, initialVolume: 8200000, behavior: "normal" },
  
  // Specific stocks to demonstrate failure states (cheap, illiquid)
  { ticker: "PENY", name: "Microcap Biomass LLC", sector: "Energy", initialPrice: 2.15, initialVolume: 350000, behavior: "cheap" },
  { ticker: "ILLQ", name: "Thin Liquidity Corp", sector: "Industrials", initialPrice: 124.50, initialVolume: 8000, behavior: "illiquid" },
  { ticker: "SHEF", name: "Local Biotech Speculative", sector: "Healthcare", initialPrice: 4.80, initialVolume: 45000, behavior: "cheap" },
  { ticker: "DRIP", name: "Dry Well Exploration", sector: "Energy", initialPrice: 0.95, initialVolume: 120000, behavior: "cheap" },
  { ticker: "MNTM", name: "Momentum Micro Tech", sector: "Information Technology", initialPrice: 15.30, initialVolume: 4500000, behavior: "breakout" }
];

export interface MarketDayData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma20?: number;
  sma50?: number;
  rsi?: number;
}

/**
 * Technical Math implemented in Typescript to mirror Python calculations exactly
 * calculates RSI(14) using Welles Wilder's smoothing
 */
export function calculateTechnicalIndicators(days: MarketDayData[]): MarketDayData[] {
  const result = [...days];
  const length = result.length;
  if (length < 50) return result;

  // 1. Calculate SMA 20
  for (let i = 19; i < length; i++) {
    const sum = result.slice(i - 19, i + 1).reduce((acc, curr) => acc + curr.close, 0);
    result[i].sma20 = Number((sum / 20).toFixed(2));
  }

  // 2. Calculate SMA 50
  for (let i = 49; i < length; i++) {
    const sum = result.slice(i - 49, i + 1).reduce((acc, curr) => acc + curr.close, 0);
    result[i].sma50 = Number((sum / 50).toFixed(2));
  }

  // 3. Calculate RSI(14) using Wilder's smoothing
  const deltas: number[] = [];
  for (let i = 1; i < length; i++) {
    deltas.push(result[i].close - result[i - 1].close);
  }

  const gains = deltas.map(d => d > 0 ? d : 0);
  const losses = deltas.map(d => d < 0 ? -d : 0);

  // Initial average gains & losses (Simple SMA)
  let avgGain = gains.slice(0, 14).reduce((sum, val) => sum + val, 0) / 14;
  let avgLoss = losses.slice(0, 14).reduce((sum, val) => sum + val, 0) / 14;

  const initialRsi = avgLoss === 0 ? 100 : 100 - (100 / (1 + (avgGain / avgLoss)));
  result[14].rsi = Number(initialRsi.toFixed(2));

  // Wilder's Exponential Smoothing
  for (let i = 15; i < length; i++) {
    const currentGain = gains[i - 1]; // Offset index as deltas length is length-1
    const currentLoss = losses[i - 1];
    
    avgGain = (avgGain * 13 + currentGain) / 14;
    avgLoss = (avgLoss * 13 + currentLoss) / 14;

    let currentRsi = 50;
    if (avgLoss === 0) {
      currentRsi = 100;
    } else {
      const rs = avgGain / avgLoss;
      currentRsi = 100 - (100 / (1 + rs));
    }
    result[i].rsi = Number(currentRsi.toFixed(2));
  }

  return result;
}

/**
 * Dynamically simulates 100 days of historical stock price data matching specific behaviors.
 */
export function simulateStockHistory(config: StockConfig): MarketDayData[] {
  const data: MarketDayData[] = [];
  const basePrice = config.initialPrice;
  const baseVolume = config.initialVolume;
  
  let price = basePrice;
  const today = new Date();

  // Create 100 business days of history
  const dates: string[] = [];
  let d = new Date(today);
  d.setDate(d.getDate() - 150); // Fetch sufficient trailing days to extract 100 index points
  
  while (dates.length < 100) {
    const dayOfWeek = d.getDay();
    if (dayOfWeek !== 0 && dayOfWeek !== 6) { // Skip weekends
      dates.push(d.toISOString().split("T")[0]);
    }
    d.setDate(d.getDate() + 1);
  }

  // Generate random walk with specific trend behaviors
  for (let i = 0; i < 100; i++) {
    let changePct = (Math.random() - 0.5) * 2; // -1% to +1% default noise
    let volumeCoeff = 0.8 + Math.random() * 0.4; // 80% to 120% of base

    // Behavior modeling
    if (config.behavior === "breakout") {
      // Accelerating price up and extreme volume at the end (days 85 to 100)
      if (i > 85) {
        changePct += 1.8; // Strong positive pressure
        volumeCoeff *= 2.5; // Big volume jump
      } else {
        changePct += 0.1; // Mild up bias
      }
    } else if (config.behavior === "oversold") {
      // Heavy sell-off, then a tiny consolidation at the end
      if (i < 85) {
        changePct -= 1.4; // Strong downtrend
        volumeCoeff *= 1.3;
      } else {
        changePct += 0.4; // Flat or mild rebound
        volumeCoeff *= 0.8;
      }
    } else if (config.behavior === "golden_cross") {
      // Forces MA20 to cross above MA50 by making standard price climb after steady flat pattern
      if (i < 50) {
        price = basePrice * 0.82; // lower price range
        changePct += (Math.random() - 0.5) * 0.5; // low volatility
      } else {
        changePct += 1.25; // sharp steady climb pushing MA20 up high
        volumeCoeff *= 1.4;
      }
    } else if (config.behavior === "momentum") {
      // Strong continuous bullish trend
      changePct += 0.65;
      volumeCoeff *= 1.2;
    } else if (config.behavior === "illiquid") {
      // Low volume noise
      changePct = (Math.random() - 0.5) * 1.5;
      volumeCoeff = 0.05 + Math.random() * 0.05; // tiny micro volume
    } else if (config.behavior === "cheap") {
      // Stay cheap
      price = basePrice + (Math.random() - 0.5) * 0.2;
      changePct = (Math.random() - 0.5) * 0.3;
    } else {
      // Standard gentle random walk
      changePct += 0.02;
    }

    // Apply change
    price = price * (1 + changePct / 100);
    if (price < 0.1) price = 0.1;

    // Daily OHLC calculations based on Close Price
    const close = Number(price.toFixed(2));
    const open = Number((close * (1 - (Math.random() - 0.5) * 0.015)).toFixed(2));
    const high = Number((Math.max(open, close) * (1 + Math.random() * 0.012)).toFixed(2));
    const low = Number((Math.min(open, close) * (1 - Math.random() * 0.012)).toFixed(2));
    const volume = Math.round(baseVolume * volumeCoeff);

    data.push({
      date: dates[i],
      open,
      high,
      low,
      close,
      volume
    });
  }

  // Calculate moving averages and smoothed indicators
  return calculateTechnicalIndicators(data);
}

// Full Python Source Codes
export const PYTHON_SOURCES = {
  "universe_loader.py": `"""
Stock Scanner Universe Loader
Provides dynamic S&P 500 ticker fetching with error handling and local fallbacks.
"""

import logging
import re
from typing import List
import requests

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class UniverseLoader:
    """Handles fetching and validation of stock universes (e.g., S&P 500)."""

    WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

    FALLBACK_TICKERS = [
        "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "BRK.B", "LLY", "AVGO", "JPM",
        "TSLA", "UNH", "V", "XOM", "MA", "HD", "PG", "COST", "JNJ", "AMD",
        "NFLX", "MRK", "ORCL", "ADBE", "CVX", "CRM", "KO", "PEP", "BAC", "TMO"
    ]

    def __init__(self, use_backup: bool = True):
        self.use_backup = use_backup

    def fetch_sp500_tickers(self) -> List[str]:
        """
        Dynamically fetches current S&P 500 tickers from Wikipedia constituents.
        """
        try:
            logger.info("Fetching S&P 500 tickers from Wikipedia...")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(self.WIKIPEDIA_URL, headers=headers, timeout=15)
            response.raise_for_status()

            html_content = response.text
            table_match = re.search(r'<table[^>]*id="constituents"[^>]*>(.*?)</table>', html_content, re.DOTALL)
            if not table_match:
                table_match = re.search(r'<table class="wikitable sortable"[^>]*>(.*?)</table>', html_content, re.DOTALL)

            if not table_match:
                raise ValueError("Could not find S&P 500 table parsing boundaries.")

            table_html = table_match.group(1)
            rows = re.findall(r'<tr>(.*?)</tr>', table_html, re.DOTALL)
            tickers = []
            
            for row in rows[1:]:
                cells = re.findall(r'<td>(.*?)</td>', row, re.DOTALL)
                if cells:
                    symbol_cell = cells[0]
                    symbol_match = re.search(r'<a[^>]*>([^<]+)</a>', symbol_cell)
                    symbol = symbol_match.group(1).strip() if symbol_match else symbol_cell.strip()
                    symbol = symbol.replace('.', '-')
                    symbol = re.sub(r'\\s+', '', symbol)
                    
                    if symbol and re.match(r'^[A-Z0-9\\-]+$', symbol):
                        tickers.append(symbol)

            if not tickers:
                raise ValueError("Parsed ticker list is empty.")

            logger.info(f"Successfully fetched {len(tickers)} S&P 500 tickers.")
            return sorted(list(set(tickers)))

        except Exception as e:
            logger.error(f"Error fetching tickers: {e}")
            if self.use_backup:
                return self.FALLBACK_TICKERS
            raise e
`,

  "data_fetcher.py": `"""
Stock Scanner Data Fetcher
Handles retrieval of historical price and volume data using yfinance.
"""

import logging
from typing import Dict, List, Optional
import pandas as pd
import yfinance as yf

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataFetcher:
    """Retrieves and packages historical market data for tickers."""

    def __init__(self, request_delay_sec: float = 0.1):
        self.request_delay_sec = request_delay_sec

    def fetch_historical_data(self, ticker: str, period: str = "3mo", interval: str = "1d") -> Optional[pd.DataFrame]:
        """
        Fetch price & volume for a single ticker. Supports 20/50 SMA & RSI lookback.
        """
        try:
            logger.info(f"Downloading historical data for {ticker} ({period})...")
            stock = yf.Ticker(ticker)
            df = stock.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data returned for ticker {ticker}.")
                return None
            
            required_cols = ["Open", "High", "Low", "Close", "Volume"]
            for col in required_cols:
                if col not in df.columns:
                    logger.error(f"Missing required '{col}' column in yfinance response.")
                    return None
                    
            df.sort_index(ascending=True, inplace=True)
            return df

        except Exception as e:
            logger.error(f"Failed to fetch {ticker}: {e}")
            return None
`,

  "filtering.py": `"""
Stock Scanner Filtering Module
Filters stocks based on price, volume thresholds, and general average liquidity.
"""

import logging
from typing import Dict, Tuple
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class QuantitativeFilter:
    """Filters stocks based on custom price, volume, and liquidity criteria."""

    def __init__(
        self,
        min_price: float = 5.0,
        min_avg_volume: int = 500000,
        min_dollar_volume: float = 5000000.0,
        volume_lookback_days: int = 20
    ):
        self.min_price = min_price
        self.min_avg_volume = min_avg_volume
        self.min_dollar_volume = min_dollar_volume
        self.volume_lookback_days = volume_lookback_days

    def evaluate_stock(self, ticker: str, df: pd.DataFrame) -> Tuple[bool, Dict[str, any]]:
        """
        Verify if a ticker satisfies deterministic constraints: price, avg volume, dollar volume.
        """
        if df is None or df.empty or len(df) < self.volume_lookback_days:
            return False, {"reason": "Insufficient daily data points available"}

        try:
            current_price = float(df["Close"].iloc[-1])
            price_pass = current_price >= self.min_price

            recent_volume = df["Volume"].tail(self.volume_lookback_days)
            avg_volume = float(recent_volume.mean())
            volume_pass = avg_volume >= self.min_avg_volume

            daily_dollar_volume = df["Close"].tail(self.volume_lookback_days) * df["Volume"].tail(self.volume_lookback_days)
            avg_dollar_volume = float(daily_dollar_volume.mean())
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
            logger.error(f"Error filtering stock {ticker}: {e}")
            return False, {"reason": f"Calculation logic failed: {str(e)}"}
`,

  "indicators.py": `"""
Technical Indicators Module
Computes mathematical indicators in native pandas/numpy format:
RSI(14), SMA20, SMA50, Momentum, and Volume Anomaly ratios.
"""

import logging
from typing import Dict, Optional
import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """Calculates quantitative financial indicators on clean historical price data."""

    @staticmethod
    def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
        """Calculates standard Relative Strength Index with Welles Wilder's smoothing."""
        delta = series.diff()
        gain = delta.clip(lower=0.0)
        loss = -delta.clip(upper=0.0)

        avg_gain = gain.rolling(window=period, min_periods=period).mean()
        avg_loss = loss.rolling(window=period, min_periods=period).mean()

        for i in range(period, len(series)):
            if pd.isna(avg_gain.iloc[i-1]) or pd.isna(avg_loss.iloc[i-1]):
                continue
            avg_gain.iloc[i] = (avg_gain.iloc[i-1] * (period - 1) + gain.iloc[i]) / period
            avg_loss.iloc[i] = (avg_loss.iloc[i-1] * (period - 1) + loss.iloc[i]) / period

        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))
        
        rsi = rsi.fillna(50.0)
        rsi.loc[avg_loss == 0] = 100.0
        return rsi

    def compute_all_indicators(self, df: pd.DataFrame) -> Optional[Dict[str, float]]:
        """Calculates indicators package (RSI, MA20, MA50, Momentum, Volume Ratio)."""
        if df is None or df.empty or len(df) < 50:
            return None

        try:
            close_prices = df["Close"].copy()
            volumes = df["Volume"].copy()
            
            sma20_series = close_prices.rolling(window=20).mean()
            sma50_series = close_prices.rolling(window=50).mean()
            rsi_series = self.calculate_rsi(close_prices, period=14)

            current_close = float(close_prices.iloc[-1])
            close_5_days_ago = float(close_prices.iloc[-6]) if len(close_prices) >= 6 else float(close_prices.iloc[0])
            momentum_5d = ((current_close - close_5_days_ago) / close_5_days_ago) * 100.0 if close_5_days_ago > 0 else 0.0

            latest_volume = float(volumes.iloc[-1])
            avg_volume_20d = float(volumes.tail(20).mean())
            volume_ratio = latest_volume / avg_volume_20d if avg_volume_20d > 0 else 1.0

            return {
                "price": current_close,
                "RSI": float(rsi_series.iloc[-1]),
                "MA20": float(sma20_series.iloc[-1]),
                "MA50": float(sma50_series.iloc[-1]),
                "momentum": momentum_5d,
                "volume_ratio": volume_ratio
            }
        except Exception as e:
            logger.error(f"Error computing indicators: {e}")
            return None
`,

  "main.py": `"""
Stock Scanner Orchestrator
Coordinates S&P 500 loading, downloading, filtering, and technical assessments.
"""

import json
import logging
import os
from typing import Dict, List, Any

from universe_loader import UniverseLoader
from data_fetcher import DataFetcher
from filtering import QuantitativeFilter
from indicators import TechnicalIndicators

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class StockScannerPipeline:
    """Orchestrates standard deterministic stock scanner operations."""

    def __init__(self, min_price=5.0, min_avg_volume=500000, min_dollar_volume=5000000.0, limit_symbols=40):
        self.loader = UniverseLoader()
        self.fetcher = DataFetcher()
        self.q_filter = QuantitativeFilter(min_price, min_avg_volume, min_dollar_volume)
        self.indicators = TechnicalIndicators()
        self.limit_symbols = limit_symbols

    def run_scanner(self) -> List[Dict[str, Any]]:
        tickers = self.loader.fetch_sp500_tickers()
        if self.limit_symbols and len(tickers) > self.limit_symbols:
            tickers = tickers[:self.limit_symbols]

        qualified_leads: List[Dict[str, Any]] = []

        for ticker in tickers:
            df = self.fetcher.fetch_historical_data(ticker, period="3mo")
            if df is None or df.empty:
                continue

            passed, filter_metrics = self.q_filter.evaluate_stock(ticker, df)
            if not passed:
                continue

            tech_metrics = self.indicators.compute_all_indicators(df)
            if not tech_metrics:
                continue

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

        # Sort the qualified items by momentum descending
        return sorted(qualified_leads, key=lambda x: x["momentum"], reverse=True)


if __name__ == "__main__":
    scanner = StockScannerPipeline(min_price=10.0, min_avg_volume=200000, limit_symbols=15)
    results = scanner.run_scanner()
    print(json.dumps(results, indent=2))
`
};
