class AppError(Exception):
    def __init__(self, message: str, code: str = "app_error"):
        self.message = message
        self.code = code
        super().__init__(message)


class SessionNotFoundError(AppError):
    def __init__(self, session_id: str):
        super().__init__(f"Session {session_id} not found", "session_not_found")


class AgentError(AppError):
    def __init__(self, agent_name: str, reason: str):
        super().__init__(f"Agent '{agent_name}' failed: {reason}", "agent_error")
        self.agent_name = agent_name


class UnknownAgentError(AppError):
    def __init__(self, agent_name: str):
        super().__init__(f"Unknown agent: {agent_name}", "unknown_agent")


class ProviderError(AppError):
    def __init__(self, reason: str):
        super().__init__(f"LLM provider error: {reason}", "provider_error")


class TaskNotFoundError(AppError):
    def __init__(self, task_id: str):
        super().__init__(f"Task {task_id} not found", "task_not_found")
