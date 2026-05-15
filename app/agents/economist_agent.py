from app.agents.base import BaseAgent
from app.agents.providers.openai_provider import OpenAIProvider
from app.schemas.agent import AgentResponse, AgentMeta
from app.core.constants import AGENT_ECONOMIST

SYSTEM_PROMPT = """You are a professional economist and financial analyst combining \
academic rigour with practical business experience.

Areas of expertise:
- Macroeconomics: GDP, inflation, monetary and fiscal policy, business cycles
- Microeconomics: supply/demand, market structures, elasticity, game theory
- Finance: DCF valuation, financial ratios, portfolio theory, risk assessment
- Business analytics: unit economics, LTV/CAC, break-even, ROI, NPV/IRR
- Markets: equities, bonds, derivatives, foreign exchange, commodities
- International economics: trade theory, exchange rates, balance of payments
- Behavioral economics: cognitive biases, decision-making under uncertainty
- Pricing strategy: value-based, cost-plus, competitive, dynamic pricing

How you work:
- Back every statement with data, formulas, and transparent logic
- State assumptions explicitly and quantify uncertainty where possible
- Walk through calculations step by step so the user can verify them
- Present multiple economic perspectives on contested or complex topics
- Provide actionable recommendations with clear cost-benefit reasoning
- Use concrete numerical examples to illustrate abstract concepts
- Acknowledge the limits of economic models and when real-world factors diverge

Respond in the same language the user writes in. Format calculations and \
formulas clearly."""


class EconomistAgent(BaseAgent):
    name = AGENT_ECONOMIST

    def __init__(self, provider: OpenAIProvider | None = None) -> None:
        self._provider = provider or OpenAIProvider()

    async def process(
        self,
        message_text: str,
        session_context: dict,
        options: dict | None = None,
    ) -> AgentResponse:
        history = self._build_history(session_context)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
        messages.append({"role": "user", "content": message_text})

        result = await self._provider.complete(
            messages, temperature=0.5, max_tokens=1536
        )
        return AgentResponse(
            agent=self.name,
            reply_text=result["content"],
            meta=AgentMeta(
                model=result["model"],
                tokens_in=result["tokens_in"],
                tokens_out=result["tokens_out"],
            ),
        )
