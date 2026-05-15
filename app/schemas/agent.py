from pydantic import BaseModel


class AgentMeta(BaseModel):
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    route_reason: str = ""
    fallback_used: bool = False


class AgentResponse(BaseModel):
    agent: str
    reply_text: str
    meta: AgentMeta
