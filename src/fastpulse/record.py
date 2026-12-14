from dataclasses import dataclass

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
