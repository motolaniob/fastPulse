from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Record:
    request_id: str
    started_at_ms: float # In ms based on wallclock start since 1970
    duration_ms: float
    method: str
    path: str
    response_bytes: int
    completed: bool

    # Optional Records
    status: int | None = None
    route_template: str | None = None
    redacted_query: list[str] | None = None # List of key names for the redacted query
    exception_type: str | None = None
    exception_traceback: str | None = None

@dataclass(frozen=True)
class WebSocketRecord:
    request_id: str
    started_at_ms: float
    duration_ms: float
    path: str
    accepted: bool # False here means handshake was rejected
    messages_in: int
    messages_out: int

    #Optional Records - None for close_code and closed_by mean that no close event was ever seen eg. connection ended with exception
    route_template: str | None = None
    redacted_query: list[str] | None = None
    close_code: int | None = None
    closed_by: str | None = None
    exception_type: str | None = None
    exception_traceback: str | None = None

def record_to_dict(record):
    if isinstance(record, Record):
        record_type = "http"
    elif isinstance(record, WebSocketRecord):
        record_type = "websocket"
    else:
        raise TypeError("Expected a Record or WebSocketRecord, got {}".format(type(record)))
    return {"record_type": record_type,**asdict(record)}

