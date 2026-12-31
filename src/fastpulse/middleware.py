import time
import traceback
from urllib.parse import parse_qsl
from uuid import uuid4


from fastpulse.context import pulse_request_context, RequestState, WebSocketState
from fastpulse.record import Record, WebSocketRecord
import logging


logger = logging.getLogger("fastpulse")
MAX_NUMBER_OF_KEYS = 50
MAX_KEY_LENGTH = 64


# For flushing records to the sink. Temporarily just a print
def emitter(connection_record):
    print(connection_record)

class FastPulseMiddleware:
    """
    This is an ASGI app that wraps any other ASGI app for the purpose of observability.
    The ASGI server calls this app once for each connection.
    The call is forwarded to the inner app.
    Should work with any ASGI app because they all follow the same scope, receive, send convention
    """
    def __init__(self, app):
        self.app = app


    async def __call__(self, scope, receive, send):
        # Divergence on scope type
        if scope["type"] == "http":
            await self._http_handler(scope, receive, send)
        elif scope["type"] == "websocket":
            await self._websocket_handler(scope, receive, send)
        else:
            await self.app(scope, receive, send)

    async def _http_handler(self, scope, receive, send):
        # Clock start for request
        started_perf = time.perf_counter() * 1000
        # Building context var
        state = RequestState(request_id=uuid4().hex, started_at_ms=time.time() * 1000, )
        state_token = pulse_request_context.set(state)

        # Send observer
        async def send_observer(message):
            outgoing = message
            if message["type"] == "http.response.start":
                state.status = message["status"]
                try:
                    header_copy = list(message.get("headers", []))
                    header_copy.append((b"x-pulse-request-id",state.request_id.encode()))
                    outgoing = {**message, "headers": header_copy}
                except Exception:
                    logger.exception("Pulse failed to send request_id")
            elif message["type"] == "http.response.body":
                state.response_bytes += len(message.get("body", b""))
                state.completed = message.get("more_body", False) == False
            await send(outgoing)

        try:
            await self.app(scope, receive, send_observer)
        except Exception as e:
            state.exception_type = type(e).__name__
            state.exception_traceback = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            raise
        finally:
            try:
                ended_perf = time.perf_counter() * 1000
                route_template = self.get_route_template(scope)
                connection_record = Record(request_id=state.request_id, started_at_ms=state.started_at_ms,
                                           duration_ms=ended_perf - started_perf, method=scope["method"],
                                           path=scope["path"],
                                           response_bytes=state.response_bytes, completed=state.completed,
                                           status=state.status, exception_type=state.exception_type,
                                           exception_traceback=state.exception_traceback,route_template=route_template,redacted_query= self.query_keys(scope))
                emitter(connection_record)
            except Exception:
                logger.exception("Pulse failed to record request")
            pulse_request_context.reset(state_token)

    async def _websocket_handler(self, scope, receive, send):
        # Clock start for request
        started_perf = time.perf_counter() * 1000
        # Building context var
        state = WebSocketState(request_id=uuid4().hex, started_at_ms=time.time() * 1000, )
        state_token = pulse_request_context.set(state)
        async def receive_observer():
            message = await receive()
            if message["type"] == "websocket.receive":
                state.messages_in += 1
            if message["type"] == "websocket.disconnect" and state.closed_by is None:
                state.close_code = message.get("code", 1005)
                state.closed_by = "client"
            return message
        async def send_observer(message):
            outgoing = message
            if message["type"] == "websocket.accept":
                state.accepted = True
                try:
                    header_copy = list(message.get("headers", []))
                    header_copy.append((b"x-pulse-request-id",state.request_id.encode()))
                    outgoing = {**message, "headers": header_copy}
                except Exception:
                    logger.exception("Pulse failed to send request_id")
            if message["type"] == "websocket.send":
                state.messages_out += 1
            if message["type"] == "websocket.close" and state.closed_by is None:
                state.close_code = message.get("code", 1000)
                state.closed_by = "server"
            await send(outgoing)

        try:
            await self.app(scope, receive_observer, send_observer)
        except Exception as e:
            state.exception_type = type(e).__name__
            state.exception_traceback = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            raise
        finally:
            try:
                ended_perf = time.perf_counter() * 1000
                route_template = self.get_route_template(scope)
                websocket_record = WebSocketRecord(request_id=state.request_id, started_at_ms=state.started_at_ms,duration_ms=ended_perf - started_perf,
                                          path=scope["path"],accepted = state.accepted,messages_in = state.messages_in,messages_out=state.messages_out,
                                                   route_template=route_template,redacted_query= self.query_keys(scope),close_code=state.close_code,closed_by=state.closed_by,
                                                   exception_type=state.exception_type,exception_traceback=state.exception_traceback)
                emitter(websocket_record)
            except Exception:
                logger.exception("Pulse failed to record request")
            pulse_request_context.reset(state_token)



    def query_keys(self, scope):
        try:
            query_string = scope.get("query_string", b"")
            if query_string:
                query_list = parse_qsl(query_string.decode("utf-8", errors="replace"), keep_blank_values=True)
                redacted_query = list (dict.fromkeys(key[:MAX_KEY_LENGTH] for key, _ in query_list))
                redacted_query = redacted_query[:MAX_NUMBER_OF_KEYS]
                if not redacted_query:
                    redacted_query = None
            else:
                redacted_query = None
            return redacted_query
        except Exception:
            logger.exception("Pulse failed to record query parameters")
            return None

    def get_route_template(self, scope):
        route = scope.get("route")
        route_template = getattr(route, "path", None)
        if not isinstance(route_template, str) or not route_template:
            route_template = None
        return route_template