"""
SQLAlchemy ORM Models Module
Defines the mapping database schemas for:
1. `signals` represent selected stock choices (BUY, WATCH, SELL)
2. `performance` represents historic backtest performance trackers
"""

import datetime
from sqlalchemy import Column, Integer, String, Float, Text, Date
from backend.database import Base


class Signal(Base):
    """
    ORM representing the signals table.
    Captures quantitative and agentic findings about high-momentum stocks.
    """
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticker = Column(String(10), index=True, nullable=False)
    date = Column(Date, default=datetime.date.today, index=True)
    decision = Column(String(10), nullable=False)  # BUY, WATCH, SELL
    score = Column(Float, nullable=False)          # Quantitative or system-ranking score
    confidence = Column(Float, nullable=False)     # Confidence ratio from model or scoring engine (0.0 to 1.0)
    reason = Column(Text, nullable=True)           # Justification markdown or sentence snippet
    risk_level = Column(String(20), nullable=True)  # low, medium, high
    time_horizon = Column(String(20), nullable=True) # intraday, swing

    def to_dict(self):
        """Converts model properties into a clean dictionary."""
        return {
            "id": self.id,
            "ticker": self.ticker,
            "date": self.date.isoformat() if self.date else None,
            "decision": self.decision,
            "score": self.score,
            "confidence": self.confidence,
            "reason": self.reason,
            "risk_level": self.risk_level or "medium",
            "time_horizon": self.time_horizon or "swing"
        }


class Performance(Base):
    """
    ORM representing the performance table.
    Tracks backtested entries, exits, holding windows, and return efficiency metrics.
    """
    __tablename__ = "performance"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticker = Column(String(10), index=True, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=False)
    
    # Map the reserved Python keyword column name 'return' correctly 
    # to the database field while binding to python property 'return_value'
    return_value = Column("return", Float, nullable=False)
    
    days_held = Column(Integer, nullable=False)

    def to_dict(self):
        """Converts model properties into a clean dictionary."""
        return {
            "id": self.id,
            "ticker": self.ticker,
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "return": self.return_value,  # Expose as 'return' to match user APIs
            "days_held": self.days_held
        }
