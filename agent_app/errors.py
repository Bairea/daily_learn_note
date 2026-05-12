class AgentAppError(Exception):
    pass


class IngestError(AgentAppError):
    pass


class RetrievalError(AgentAppError):
    pass
