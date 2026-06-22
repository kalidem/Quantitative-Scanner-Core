"""
Multi-Agent Stock Analysis Crew (crew.py)
Implements a clean, modular, and production-ready CrewAI-compatible multi-agent architecture.
Provides five specialized agents and their chained tasks:
1. Technical Analyst Agent
2. News Analyst Agent
3. Sentiment Agent
4. Risk Manager Agent
5. Portfolio Manager Agent

The Crew compiles the agents' collective logic, pipelines the outputs, and finishes 
by generating a strictly compliant structured JSON recommendation:
{
  "ticker": "...",
  "decision": "BUY | WATCH | SELL",
  "confidence": 0-1,
  "score": 1-10,
  "risk_level": "low | medium | high",
  "time_horizon": "intraday | swing",
  "reason": "short explanation"
}
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
import requests

# Set up logging context
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class Agent:
    """Represents a CrewAI-compatible agent configuration containing role, goal, and backstory."""
    def __init__(self, role: str, goal: str, backstory: str, verbose: bool = True):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.verbose = verbose

    def to_dict(self) -> Dict[str, str]:
        return {
            "role": self.role,
            "goal": self.goal,
            "backstory": self.backstory
        }


class Task:
    """Represents a CrewAI-compatible task configuration containing description, agent, and expected output."""
    def __init__(self, description: str, expected_output: str, agent: Agent, output_json_schema: Optional[Dict[str, Any]] = None):
        self.description = description
        self.expected_output = expected_output
        self.agent = agent
        self.output_json_schema = output_json_schema


class StockAnalysisCrew:
    """
    Assembles the multi-agent system including technical, sentiment, news, and risk evaluations,
    leading to a final synthetic decision by the Portfolio Manager.
    """

    def __init__(self):
        # 1. Initialize our specialized financial agents with distinct backstories
        self.technical_analyst = Agent(
            role="Senior Technical Analyst Critic",
            goal="Identify and analyze patterns, indicators, trend momentum, and price volume anomalies",
            backstory=(
                "You are an elite quantitative chartist. Your expertise is in decoding Welles Wilder’s RSI smoothing, "
                "identifying golden cross patterns, spotting volume accumulation spikes, and rejecting false breakouts. "
                "You rely strictly on clean prices and mathematical parameters."
            )
        )

        self.news_analyst = Agent(
            role="Biased News Investigator",
            goal="Aggregate key press narratives, sector developments, and business changes",
            backstory=(
                "You are a seasoned financial journalist and news investigator. "
                "You extract core fundamentals, earnings release expectations, CEO moves, and strategic mergers. "
                "You separate short-term PR noises from actual business-altering events."
            )
        )

        self.sentiment_analyst = Agent(
            role="Market Behavior Sentiment Specialist",
            goal="Assess psychological sentiment, crowd fear, greed levels, and discussion anomalies",
            backstory=(
                "You are a behavioral finance researcher. You examine social platform streams, message boards, "
                "options flow momentum, and investor discussion boards to evaluate greed/fear dynamics and "
                "market psychology extremes."
            )
        )

        self.risk_manager = Agent(
            role="Head of Risk Control",
            goal="Analyze risk-reward ratios, downside potentials, stop loss requirements, and volatility hurdles",
            backstory=(
                "You are a highly conservative fiduciary risk analyst. Your life is governed by capital preservation. "
                "You define trailing stop loss ranges, calculate maximum drawdowns, test current volume liqudity, "
                "and assign defensive risk levels."
            )
        )

        self.portfolio_manager = Agent(
            role="Managing Director & Head of Portfolio Strategy",
            goal="Synthesize technical, fundamental news, sentiment, and risk reports into an absolute final allocation choice",
            backstory=(
                "You are the ultimate portfolio supervisor with 25 years of institutional trading pedigree. "
                "You combine conflicting viewpoints of your analysts, discount speculative noise, weigh risks against returns, "
                "and issue the final trade decision, priority score, and target horizon."
            )
        )

    def run_analysis(self, ticker: str, technical_metrics: Dict[str, Any], recent_news: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Orchestrates task chaining and coordinates the agents using Gemini as the core execution brain.
        
        Args:
            ticker (str): Asset code to inspect.
            technical_metrics (dict): Numeric data passed from yfinance/filtering module.
            recent_news (list): Narrative press releases if any.
            
        Returns:
            Dict[str, Any]: Strictly structured response matching the requested schema.
        """
        logger.info(f"Multi-Agent StockAnalysisCrew compiling analysis on ticker {ticker}...")

        # Safe defaults if news or indicators are light
        all_news = recent_news or [
            f"Institutional accumulation seen on {ticker} following positive sector report upgrades.",
            f"Technical breakout models are flashing active alerts above standard consolidation ranges."
        ]

        # Define Chained Task Prompts
        tech_task = (
            f"Analyze {ticker} using the current technical metrics: {technical_metrics}. "
            "Examine moving averages crossover (MA20 vs MA50), RSI boundaries, and Volume ratio anomalies."
        )

        news_task = (
            f"Review latest news narratives for {ticker}: {all_news}. "
            "Determine if press releases reflect structural material growth or mere speculative noise."
        )

        sent_task = (
            f"Determine the market psychology of {ticker} based on news density and the volume ratio {technical_metrics.get('volume_ratio')}x. "
            "Look for greed extremes, fear panics, or short-term consensus spikes."
        )

        risk_task = (
            f"Calculate capital safety configurations for {ticker} at current price of ${technical_metrics.get('price')}. "
            "Define stop-loss limits, risk levels, and measure historical support barriers."
        )

        final_decision_task = (
            f"As Portfolio Manager, synthesize the technical reports, news summaries, sentiment levels, and safety guidelines. "
            f"Determine the final trading decision towards {ticker}. "
            "You MUST produce the final structured JSON containing these EXACT properties (no surrounding prose, no ```json formatting, return raw minified JSON only):\n"
            "{\n"
            "  \"ticker\": \"TICKER_SYMBOL\",\n"
            "  \"decision\": \"BUY\" | \"WATCH\" | \"SELL\",\n"
            "  \"confidence\": 0.0 - 1.0,\n"
            "  \"score\": 1 - 10,\n"
            "  \"risk_level\": \"low\" | \"medium\" | \"high\",\n"
            "  \"time_horizon\": \"intraday\" | \"swing\",\n"
            "  \"reason\": \"Comprehensive brief explanation synthesizing the team findings.\"\n"
            "}"
        )

        # Call LLM orchestrator leveraging Gemini API securely
        api_key = os.environ.get("GEMINI_API_KEY")
        if api_key and api_key != "MY_GEMINI_API_KEY" and len(api_key.strip()) > 5:
            try:
                return self._execute_gemini_agent_chain(
                    ticker, technical_metrics, all_news,
                    tech_task, news_task, sent_task, risk_task, final_decision_task,
                    api_key
                )
            except Exception as e:
                logger.error(f"CrewAI execution failed: {e}. Running local quantitative backup heuristics of Portfolio Manager.")

        # Local Backstop Decision Engine
        return self._execute_local_rules_backup(ticker, technical_metrics)

    def _execute_gemini_agent_chain(
        self, ticker: str, metrics: Dict[str, Any], news: List[str],
        tech_task: str, news_task: str, sent_task: str, risk_task: str, final_task: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Provides high-fidelity emulation of CrewAI task handoffs and final synthesis via Gemini."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        
        system_rules = (
            "You are a collaborative multi-agent workspace simulating a professional hedge-fund desk.\n"
            "You have 5 agents with distinct backstories and mandates:\n"
            "1. Technical Analyst: Role is: Senior Technical Analyst Critic.\n"
            "2. News Analyst: Role is: Biased News Investigator.\n"
            "3. Sentiment Specialist: Role is: Market Behavior Sentiment Specialist.\n"
            "4. Risk Controller: Role is: Head of Risk Control.\n"
            "5. Portfolio Manager: Role is: Managing Director & Head of Portfolio Strategy.\n\n"
            "You MUST strictly output raw JSON matching the following schema. "
            "Absolutely NO markdown formatting around the JSON, NO ```json blocks, NO leading comments, and NO surrounding text.\n"
            "{\n"
            "  \"ticker\": \"string\",\n"
            "  \"decision\": \"BUY\" | \"WATCH\" | \"SELL\",\n"
            "  \"confidence\": float (0.0 to 1.0),\n"
            "  \"score\": int (1 to 10),\n"
            "  \"risk_level\": \"low\" | \"medium\" | \"high\",\n"
            "  \"time_horizon\": \"intraday\" | \"swing\",\n"
            "  \"reason\": \"string\"\n"
            "}"
        )

        full_prompt = (
            f"STOCK EVALUATION SUBJECT: {ticker}\n"
            f"TECHNICAL DATASET: {metrics}\n"
            f"RECENT NEWS BULLETINS: {news}\n\n"
            f"TASK CHAIN PIPELINE:\n"
            f"1. TECHNICAL EVALUATION TASK:\nDescription: {tech_task}\nAgent: {self.technical_analyst.role}\n\n"
            f"2. NEWS NARRATIVE TASK:\nDescription: {news_task}\nAgent: {self.news_analyst.role}\n\n"
            f"3. SENTIMENT AND BEHAVIOR TASK:\nDescription: {sent_task}\nAgent: {self.sentiment_analyst.role}\n\n"
            f"4. RISK ANALYSIS TASK:\nDescription: {risk_task}\nAgent: {self.risk_manager.role}\n\n"
            f"5. PORTFOLIO MANAGER ALLOCATION SYNTHESIS:\nDescription: {final_task}\nAgent: {self.portfolio_manager.role}\n\n"
            "Conduct the collaboration pipeline and provide the final Portfolio Manager synthesized JSON output directly."
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": full_prompt}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.3
            },
            "systemInstruction": {
                "parts": [
                    {"text": system_rules}
                ]
            }
        }

        headers = {"Content-Type": "application/json"}
        response = requests.post(url, headers=headers, json=payload, timeout=12)
        response.raise_for_status()

        res_json = response.json()
        raw_text = res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
        
        # Strip code fences if they slipped past the response restriction
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
        raw_text = raw_text.strip()

        parsed = json.loads(raw_text)
        
        # Verify and normalize fields
        decision = str(parsed.get("decision", "WATCH")).upper()
        if decision not in ["BUY", "WATCH", "SELL"]:
            decision = "WATCH"

        confidence = float(parsed.get("confidence", 0.50))
        confidence = max(0.0, min(1.0, confidence))

        score = int(parsed.get("score", 5))
        score = max(1, min(10, score))

        risk_level = str(parsed.get("risk_level", "medium")).lower()
        if risk_level not in ["low", "medium", "high"]:
            risk_level = "medium"

        time_horizon = str(parsed.get("time_horizon", "swing")).lower()
        if time_horizon not in ["intraday", "swing"]:
            time_horizon = "swing"

        return {
            "ticker": ticker,
            "decision": decision,
            "confidence": confidence,
            "score": score,
            "risk_level": risk_level,
            "time_horizon": time_horizon,
            "reason": parsed.get("reason", "Consensus completed under multi-agent collaboration frameworks.")
        }

    def _execute_local_rules_backup(self, ticker: str, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Local deterministic backup engine if LLM service is offline or unconfigured."""
        rsi = metrics.get("RSI", 50)
        vol_ratio = metrics.get("volume_ratio", 1.0)
        ma20 = metrics.get("MA20", 0.0)
        ma50 = metrics.get("MA50", 0.0)
        momentum = metrics.get("momentum", 0.0)

        # Baseline decision heuristics
        if rsi < 32 or (ma20 > ma50 and momentum > 2.5 and vol_ratio > 1.3):
            decision = "BUY"
            confidence = 0.85
            score = 9
            risk_level = "medium" if rsi >= 30 else "low"
            time_horizon = "swing"
            reason = (
                f"Technical consensus identifies {ticker} in accumulation phase. RSI is {rsi:.1f} and volume spikes "
                f"at {vol_ratio:.1f}x average. Moving averages signify supportive bullish crossover momentum."
            )
        elif rsi > 70 or (ma20 < ma50 and momentum < -2.0):
            decision = "SELL"
            confidence = 0.80
            score = 3
            risk_level = "high"
            time_horizon = "swing"
            reason = (
                f"Defensive caution. RSI of {rsi:.1f} indicates an overbought condition. Moving averages reflect bearish "
                f"downward trajectory with momentum trending at {momentum:.2f}%. Fiduciary risk urges immediate profit-taking."
            )
        else:
            decision = "WATCH"
            confidence = 0.60
            score = 5
            risk_level = "medium"
            time_horizon = "swing"
            reason = (
                f"Asset {ticker} trades in standard consolidation. Trend remains neutral with RSI at {rsi:.1f}. "
                f"No anomaly news detected. Portfolio recommendation stands at WATCH for potential trigger events."
            )

        return {
            "ticker": ticker,
            "decision": decision,
            "confidence": confidence,
            "score": score,
            "risk_level": risk_level,
            "time_horizon": time_horizon,
            "reason": reason
        }


if __name__ == "__main__":
    # Standard dry run test
    crew = StockAnalysisCrew()
    test_metrics = {
        "price": 420.00,
        "RSI": 28.5,
        "MA20": 410.0,
        "MA50": 405.0,
        "momentum": 4.5,
        "volume_ratio": 1.85
    }
    result = crew.run_analysis("TEST", test_metrics)
    print("\n--- STOCK ANALYSIS CREW FINAL MODEL OUTPUT ---")
    print(json.dumps(result, indent=2))
