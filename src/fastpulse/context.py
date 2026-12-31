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
@dataclass
class WebSocketState:
    request_id: str
    started_at_ms: float
    messages_in: int = 0
    messages_out: int = 0
    accepted: bool = False
    close_code: int | None = None
    closed_by: str | None = None
    exception_type: str | None = None
    exception_traceback: str | None = None

# Context Var for Request State values listed above
pulse_request_context: ContextVar[RequestState | WebSocketState] = ContextVar("pulse_request_context")