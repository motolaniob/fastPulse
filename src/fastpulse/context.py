from dataclasses import dataclass
from contextvars import ContextVar



@dataclass
class RequestState:
    request_id: str
    started_at_ms: float
    status: int | None = None
    response_bytes: int = 0
    completed: bool = False
    exception_type: str | None = None
    exception_traceback: str | None = None

# Context Var for Request State values listed above
pulse_request_context: ContextVar[RequestState] = ContextVar("pulse_request_context")