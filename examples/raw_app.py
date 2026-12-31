# Test raw asgi application for debugging and testing FastPulse
import asyncio
import time

COUNTER_KEY = "pulse.counter.sink.practice"
async def application(scope, receive, send):
    print(scope)
    # Helper Functions logged_receive -> printed receive in terminal,
    # logged_send -> printed send in terminal,
    # response_helper -> takes status code and content and does send for http response start and body
    async def logged_receive():
        message = await receive()
        print(message)
        return message
    async def logged_send(message):
        print(message)
        await send(message)
    async def response_helper(status, content):
        await logged_send({"type":"http.response.start", "status": status, "headers": [(b"content-type", b"text/plain")]})
        await logged_send({"type": "http.response.body", "body": content.encode("utf-8")})
    # Helpers for websocket responses
    async def ws_echo():
        while True:
            message = await logged_receive()
            if message["type"] == "websocket.disconnect":
                return
            if message.get("text") is not None:
                await logged_send({"type": "websocket.send", "text": message["text"]})
            else:
                await logged_send({"type": "websocket.send", "bytes": message["bytes"]})
    async def ws_close():
        await logged_receive()
        await logged_send({"type": "websocket.close","code": 1000})
        return
    async def ws_boom():
        await logged_receive()
        raise RuntimeError("ws-boom")
    handlers = {"/ws/echo": ws_echo, "/ws/close": ws_close, "/ws/boom": ws_boom}
    # ASGI app - HTTP section
    if scope["type"] == "http":
        method = scope["method"]
        path = scope["path"]
        if path == "/":
            await logged_receive()
            await response_helper(200, "hello")
        elif path == "/empty":
            await logged_receive()
            await response_helper(200, "")
        elif path == "/slow":
            await logged_receive()
            await asyncio.sleep(3)
            await response_helper(200, "hello")
        elif path == "/block":
            await logged_receive()
            time.sleep(3)
            await response_helper(200, "hello")
        elif path == "/boom":
            await logged_receive()
            raise RuntimeError("boom")
        elif path == '/late-boom':
            await logged_receive()
            await logged_send({"type":"http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
            raise RuntimeError("late-boom")
        elif path == "/count":
            await logged_receive()
            counter = scope.get("state", {}).get(COUNTER_KEY)
            if counter:
                counter["count"] += 1
                await response_helper(200, str(counter["count"]))
            else:
                await response_helper(200, "counter not present")
        elif path == "/echo":
            if method != "POST":
                await response_helper(405, "method not allowed")
            else:
                bytes_buffer = b""
                while True:
                    event_received = await logged_receive()
                    if event_received["type"] != "http.request":
                        return
                    bytes_buffer += event_received.get("body", b"")
                    if not event_received.get("more_body", False):
                        await response_helper(200, bytes_buffer.decode("utf-8"))
                        break
        else:
            await logged_receive()
            await response_helper(404, "not found")
        await logged_receive()
    # ASGI APP - Handling Lifespan
    elif scope["type"] == "lifespan":
        while True:
            message = await logged_receive()
            if message["type"] == "lifespan.startup":
                state = scope.get("state")
                if state is not None:
                    state[COUNTER_KEY] = {"count": 0}
                else:
                    print("no state, sink not created")
                await logged_send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                counter = scope.get("state", {}).get(COUNTER_KEY)
                if counter:
                    print(counter["count"])
                await logged_send({"type": "lifespan.shutdown.complete"})
                return
    # ASGI APP - Handling Websockets
    elif scope["type"] == "websocket":
        await logged_receive()
        handler = handlers.get(scope["path"])
        if handler:
            await logged_send({"type": "websocket.accept"})
            await handler()
        else:
            await logged_send({"type": "websocket.close","code": 4404})




