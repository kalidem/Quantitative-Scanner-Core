"""
Pydantic Schemas Module
Contains data validation models for API serialization and documentation parsing.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
import datetime


class SignalBase(BaseModel):
    ticker: str = Field(..., max_length=10, description="The ticker stock symbol (e.g. AAPL)")
    date: Optional[datetime.date] = Field(default=None, description="The date the signal was computed")
    decision: str = Field(..., description="Action recommendation: BUY, WATCH, or SELL")
    score: float = Field(..., description="Evaluation scanner scoring")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Agent confidence metrics (0.0 - 1.0)")
    reason: str = Field(..., description="Justification textual reasoning snippet")
    risk_level: Optional[str] = Field(default="medium", description="System risk evaluation level (low / medium / high)")
    time_horizon: Optional[str] = Field(default="swing", description="Suggested position time horizon (intraday / swing)")


class SignalCreate(SignalBase):
    pass


class SignalResponse(SignalBase):
    id: int

    class Config:
        from_attributes = True


class PerformanceBase(BaseModel):
    ticker: str = Field(..., max_length=10, description="The ticker stock symbol")
    entry_price: float = Field(..., gt=0.0, description="Simulated buy price during entry signal")
    exit_price: float = Field(..., gt=0.0, description="Simulated sell price during target closure")
    return_value: float = Field(..., alias="return", description="Simulated returns pct or cash delta")
    days_held: int = Field(..., ge=1, description="Simulation length parameter")


class PerformanceCreate(PerformanceBase):
    pass


class PerformanceResponse(BaseModel):
    id: int
    ticker: str
    entry_price: float
    exit_price: float
    return_: float = Field(..., alias="return")
    days_held: int

    class Config:
        from_attributes = True
        populate_by_name = True


class ScanTriggerConfig(BaseModel):
    """Configuration overrides when running the stock scanning routine."""
    tickers_override: Optional[List[str]] = Field(default=None, description="Provide a custom set of symbols to check (resorts to S&P 500 loader if empty)")
    min_price: Optional[float] = Field(default=5.0, description="Ignore scanner results below this price value")
    volume_threshold: Optional[int] = Field(default=100000, description="Exclude low-frequency stocks with volume less than this threshold")
    apply_agent_override: Optional[bool] = Field(default=True, description="When true, executes multi-agent confidence and reasoning overrides")
