"""
FastAPI Application Entry Point (main.py)
Implements FastAPI controllers, database triggers, integration hook routers, and seeding.
"""

import sys
import os
import datetime
import random
import logging
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

# Resolve internal project path directories
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import engine, Base, get_db
from backend.models import Signal, Performance
from backend.schemas import (
    SignalResponse, 
    PerformanceResponse, 
    ScanTriggerConfig,
    PerformanceCreate
)
from backend.integrations import ScannerIntegration, MultiAgentSystem, ScoringEngine
from backend.pipeline_orchestrator import StockPipelineOrchestrator

# Setup application-wide logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Initialize database tables on startup (creates SQLite database file locally automatically)
try:
    logger.info("Initializing relational database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully.")
except Exception as e:
    logger.error(f"Critical error initializing database tables: {e}", exc_info=True)

# Instantiate FastAPI Applet
app = FastAPI(
    title="Quantitative Investment & Multi-Agent Scanning Core",
    description="Scalable FastAPI layer for deterministic market screening and LLM-based agent consensus.",
    version="1.0.0"
)

# Configure Cross-Origin Resource Sharing (CORS) properties
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def seed_initial_records():
    """Seed sample data if the tables are empty to ensure a flawless initial UX."""
    db = next(get_db())
    try:
        # Check if signals table is empty
        if db.query(Signal).count() == 0:
            logger.info("Seeding initial mock signals for historical context...")
            sample_tickers = ["NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "TSLA", "META"]
            g_reasons = [
                "### Technical Consensus Analysis\n* **Technical Critic:** Strong uptrend verified. Sector asset is breaking out on high relative volume. Both boundary SMAs are parallel.\n* **Sentiment Analyst:** Market chatter reflects overwhelming momentum interest around advanced semiconductor AI releases.\n* **Risk Officer:** Strong BUY recommendation. Set safety trailing exits at 6% below standard support lines.",
                "### Technical Consensus Analysis\n* **Technical Critic:** Oscillators are currently resting in a severe oversold condition (< 28). Technical indicators flag strong reversal probability.\n* **Sentiment Analyst:** Heavy short capitalization is easing. Standard news signals reflect institutional block purchases.\n* **Risk Officer:** Highly favorable BUY bias. High-quality support levels established near current price levels.",
                "### Technical Consensus Analysis\n* **Technical Critic:** SMA20 crossed below SMA50. Highly defensive trend alignment is intact.\n* **Sentiment Analyst:** Neutral news volume, without significant institutional catalysts.\n* **Risk Officer:** Recommendation stands at WATCH. Keep capital dry until moving average reversal signs confirm."
            ]
            
            for i, ticker in enumerate(sample_tickers):
                decision = "BUY" if i % 3 == 0 else ("WATCH" if i % 3 == 1 else "SELL")
                # Seed yesterday
                db.add(Signal(
                    ticker=ticker,
                    date=datetime.date.today() - datetime.timedelta(days=1),
                    decision=decision,
                    score=float(random.randint(6, 10)) if decision == "BUY" else float(random.randint(2, 6)),
                    confidence=round(random.uniform(0.65, 0.95), 2),
                    reason=random.choice(g_reasons),
                    risk_level=random.choice(["low", "medium", "high"]),
                    time_horizon="swing"
                ))
            db.commit()

        # Check if performance table is empty
        if db.query(Performance).count() == 0:
            logger.info("Seeding initial mock model backtest records...")
            sample_perf = [
                {"ticker": "NVDA", "entry_price": 120.50, "exit_price": 138.40, "return_value": 14.85, "days_held": 18},
                {"ticker": "AAPL", "entry_price": 172.10, "exit_price": 180.50, "return_value": 4.88, "days_held": 14},
                {"ticker": "TSLA", "entry_price": 210.00, "exit_price": 195.30, "return_value": -7.00, "days_held": 8},
                {"ticker": "META", "entry_price": 450.00, "exit_price": 508.50, "return_value": 13.00, "days_held": 22},
                {"ticker": "AMZN", "entry_price": 168.00, "exit_price": 182.20, "return_value": 8.45, "days_held": 12},
            ]
            for perf in sample_perf:
                db.add(Performance(
                    ticker=perf["ticker"],
                    entry_price=perf["entry_price"],
                    exit_price=perf["exit_price"],
                    return_value=perf["return_value"],
                    days_held=perf["days_held"]
                ))
            db.commit()
            logger.info("Database seed complete.")
    except Exception as e:
        logger.error(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()


@app.get("/api/health")
def api_health():
    """Healthcheck endpoint verifying server and DB status."""
    db = next(get_db())
    try:
        # Quick database connection healthcheck query
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected", "utc_timestamp": datetime.datetime.utcnow().isoformat()}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
    finally:
        db.close()


@app.get("/api/pipeline/run")
def run_system_pipeline(
    limit: int = Query(default=15, description="Max S&P 500 tickers to fetch for speed and API quota control"),
    min_price: float = Query(default=5.0, description="Minimum price filter criteria"),
    min_volume: int = Query(default=100000, description="Minimum volume filter criteria"),
    db: Session = Depends(get_db)
):
    """
    GET /api/pipeline/run
    Executes the comprehensive, integrated 8-Step Corporate Quant Scanner & Multi-Agent Consensus pipeline.
    """
    try:
        orchestrator = StockPipelineOrchestrator(db)
        result = orchestrator.run_full_pipeline(
            min_price=min_price,
            min_volume=min_volume,
            max_universe_limit=limit
        )
        return result
    except Exception as e:
        logger.error(f"Failed full 8-step pipeline execution: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"8-Step pipeline run failed: {str(e)}")


@app.get("/api/scan")
def trigger_scanner(
    limit: int = Query(default=15, description="Limit max ticker downloads to keep API usage light"),
    min_price: float = Query(default=5.0, description="Minimum price filter criteria"),
    min_volume: int = Query(default=100000, description="Minimum volume filter criteria"),
    apply_agents: bool = Query(default=True, description="When true, executes Multi-Agent reviews"),
    db: Session = Depends(get_db)
):
    """
    GET /api/scan
    Main orchestrator endpoint that:
    1. Triggers the yfinance/pandas quantitative search pipeline.
    2. Runs the Scoring and Multi-Agent consensus mechanics for all passing setups.
    3. Commits the findings into the sqlite/postgres 'signals' table.
    4. Yields the results instantly.
    """
    logger.info("Initializing scanning API call...")
    try:
        # 1. Trigger numerical scanner
        scanned_stocks = ScannerIntegration.run_scan_pipeline(
            min_price=min_price,
            volume_threshold=min_volume,
            limit_symbols=limit
        )

        if not scanned_stocks:
            logger.info("Scanner complete, but zero setups passed quantitative rules.")
            return {
                "message": "Scan executed. No ticker setups fulfilled core criteria today.",
                "candidates_found": 0,
                "signals": []
            }

        new_signals = []
        # 2. Iterate candidates through Agent consensuses and scoring
        for stock in scanned_stocks:
            ticker = stock["ticker"]
            
            if apply_agents:
                # Orchestrate Technical, Sentiment, and Risk agents
                consensus = MultiAgentSystem.run_consensus(ticker, stock)
            else:
                # Direct simple deterministic mapping if agents are disabled
                score = ScoringEngine.compute_priority_score(stock)
                decision = "BUY" if stock["RSI"] < 35 else "WATCH"
                consensus = {
                    "decision": decision,
                    "score": score,
                    "confidence": 0.50,
                    "reason": f"Heuristic scan setup. RSI holds at {stock['RSI']}. Evaluated without Agent consensus."
                }

            # 3. Save findings to Database
            signal_entry = Signal(
                ticker=ticker,
                date=datetime.date.today(),
                decision=consensus["decision"],
                score=consensus["score"],
                confidence=consensus["confidence"],
                reason=consensus["reason"],
                risk_level=consensus.get("risk_level", "medium"),
                time_horizon=consensus.get("time_horizon", "swing")
            )
            db.add(signal_entry)
            new_signals.append(signal_entry)

        db.commit()
        
        # Serialize response list in clean dictionary layout matching Signal schemas
        serialized = [sig.to_dict() for sig in new_signals]
        
        logger.info(f"Scan complete. Successfully populated {len(serialized)} signal entries inside database.")
        return {
            "message": "Scan pipeline executed successfully.",
            "candidates_found": len(serialized),
            "signals": serialized
        }

    except Exception as e:
        logger.error(f"Scan API core system failure: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Pipeline run failed: {str(e)}")


@app.get("/api/signals")
def get_latest_signals(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    GET /api/signals
    Retrieves the most recent stock signal recordings computed by the system.
    """
    try:
        # Fetch the signals ordered by latest date and id
        results = db.query(Signal).order_by(Signal.date.desc(), Signal.id.desc()).limit(limit).all()
        return [sig.to_dict() for sig in results]
    except Exception as e:
        logger.error(f"Error loading signals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
def get_past_signals(
    ticker: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    GET /api/history
    Retrieve past signals. Supports optional query filters by stock ticker.
    """
    try:
        query = db.query(Signal)
        if ticker:
            query = query.filter(Signal.ticker == ticker.upper())
        results = query.order_by(Signal.date.desc(), Signal.id.desc()).limit(limit).all()
        return [sig.to_dict() for sig in results]
    except Exception as e:
        logger.error(f"Error loading historical list: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/performance")
def get_performance_stats(
    db: Session = Depends(get_db)
):
    """
    GET /api/performance
    Exposes track records of backtests, entries, exits, and percentage yields.
    """
    try:
        results = db.query(Performance).order_by(Performance.id.desc()).all()
        return [perf.to_dict() for perf in results]
    except Exception as e:
        logger.error(f"Error reading performance logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/performance")
def create_performance_record(
    payload: PerformanceCreate,
    db: Session = Depends(get_db)
):
    """
    POST /api/performance
    Creates a new trade/backtest performance tracking event inside the database.
    """
    try:
        entry = Performance(
            ticker=payload.ticker.upper(),
            entry_price=payload.entry_price,
            exit_price=payload.exit_price,
            return_value=payload.return_value,
            days_held=payload.days_held
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry.to_dict()
    except Exception as e:
        logger.error(f"Error inserting performance event: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    # Local terminal running configuration
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
