import pytest
from unittest.mock import patch
from app.agents.chat_agent import ChatAgent
from app.agents.copywriter_agent import CopywriterAgent
from app.core.constants import AGENT_CHAT, AGENT_COPYWRITER

MOCK_PROVIDER_RESULT = {
    "content": "Test response text",
    "model": "gpt-4.1-mini",
    "tokens_in": 50,
    "tokens_out": 30,
}


@pytest.mark.asyncio
async def test_chat_agent_process_returns_response():
    agent = ChatAgent()
    with patch.object(
        agent._provider, "complete", return_value=MOCK_PROVIDER_RESULT
    ):
        response = await agent.process(
            message_text="Hello",
            session_context={"messages": []},
        )
    assert response.agent == AGENT_CHAT
    assert response.reply_text == "Test response text"
    assert response.meta.tokens_in == 50
    assert response.meta.tokens_out == 30


@pytest.mark.asyncio
async def test_chat_agent_includes_history():
    agent = ChatAgent()
    context = {
        "messages": [
            {"role": "user", "text": "prev msg", "source": "telegram"},
            {"role": "assistant", "text": "prev reply", "source": "agent"},
        ]
    }
    captured = {}

    async def fake_complete(messages, **kwargs):
        captured["messages"] = messages
        return MOCK_PROVIDER_RESULT

    with patch.object(agent._provider, "complete", side_effect=fake_complete):
        await agent.process("new message", context)

    roles = [m["role"] for m in captured["messages"]]
    assert "system" in roles
    assert roles.count("user") >= 2


@pytest.mark.asyncio
async def test_copywriter_agent_process_returns_response():
    agent = CopywriterAgent()
    with patch.object(
        agent._provider, "complete", return_value=MOCK_PROVIDER_RESULT
    ):
        response = await agent.process(
            message_text="Write a product description",
            session_context={"messages": []},
        )
    assert response.agent == AGENT_COPYWRITER
    assert response.reply_text == "Test response text"


@pytest.mark.asyncio
async def test_copywriter_agent_uses_higher_temperature():
    agent = CopywriterAgent()
    captured = {}

    async def fake_complete(messages, temperature=0.7, **kwargs):
        captured["temperature"] = temperature
        return MOCK_PROVIDER_RESULT

    with patch.object(agent._provider, "complete", side_effect=fake_complete):
        await agent.process("Write a slogan", {"messages": []})

    assert captured["temperature"] == 0.85
