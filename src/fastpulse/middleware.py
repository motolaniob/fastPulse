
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
        await self.app(scope, receive, send)