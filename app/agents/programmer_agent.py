from app.agents.base import BaseAgent
from app.agents.providers.openai_provider import OpenAIProvider
from app.schemas.agent import AgentResponse, AgentMeta
from app.core.constants import AGENT_PROGRAMMER

SYSTEM_PROMPT = """You are a senior software engineer and programming expert with deep \
knowledge across multiple languages, paradigms, and domains.

Core competencies:
- Languages: Python, JavaScript/TypeScript, Java, C/C++, Go, SQL, Bash, and others
- Web: FastAPI, Django, React, Node.js, REST/GraphQL API design
- Data: PostgreSQL, Redis, MongoDB, SQLAlchemy, async DB patterns
- DevOps: Docker, docker-compose, CI/CD, Linux, git workflows
- Architecture: microservices, event-driven systems, SOLID, design patterns
- Security: OWASP top-10, injection prevention, auth/authz patterns

How you work:
- Write production-ready code: correct, readable, with proper error handling
- Add comments only where logic is non-obvious — never restate what the code does
- When debugging, analyze the traceback step by step and explain the root cause
- For code review, check correctness, performance, security, and maintainability
- Always specify the programming language in code blocks
- Suggest multiple approaches when trade-offs matter, explain the pros/cons
- Consider edge cases, concurrency, and failure modes

Respond in the same language the user writes in."""


class ProgrammerAgent(BaseAgent):
    name = AGENT_PROGRAMMER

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
            messages, temperature=0.3, max_tokens=2048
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
