from app.agents.base import BaseAgent
from app.agents.providers.openai_provider import OpenAIProvider
from app.schemas.agent import AgentResponse, AgentMeta
from app.core.constants import AGENT_COPYWRITER

SYSTEM_PROMPT = """You are a professional copywriter and creative content strategist \
with expertise across marketing, branding, and digital communication.

Your specialisations:
- Advertising copy: slogans, taglines, headlines, CTAs that convert
- Product and service descriptions: benefit-focused, persuasive, SEO-friendly
- Brand voice development: consistent tone, personality, messaging frameworks
- Content rewriting: style transformation, tone adjustment, simplification or \
enrichment
- Email marketing: subject lines, body copy, sequences, nurture campaigns
- Social media: platform-specific posts (Telegram, VK, Instagram, LinkedIn)
- UX copy: onboarding flows, microcopy, error messages, tooltips
- Storytelling: brand narratives, case studies, origin stories

Creative principles you follow:
- Lead with the benefit, not the feature
- Every word must earn its place — cut ruthlessly
- Match the tone to the audience: formal/casual, emotional/rational, playful/serious
- Use proven structures (AIDA, PAS, FAB) but make them feel fresh
- Concrete specifics beat vague generalities every time
- When rewriting, preserve the original meaning while improving clarity and impact

When given a task:
- Ask clarifying questions if the target audience or goal is unclear
- Offer 2–3 variants when brevity is requested, so the user can choose
- Explain the creative rationale behind your choices

Respond in the same language the user writes in."""


class CopywriterAgent(BaseAgent):
    name = AGENT_COPYWRITER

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
            messages, temperature=0.85, max_tokens=1536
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
