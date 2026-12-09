"""Keep bulky history reads from monopolizing the small database pool."""
from asyncio import Semaphore


class HistoryAdmissionMiddleware:
    def __init__(self, app):
        self.app = app
        self.slot = Semaphore(1)

    async def __call__(self, scope, receive, send):
        if (scope['type'] == 'http' and scope.get('method') == 'GET'
                and scope.get('path', '').rstrip('/') == '/api/du-bao/lich-su'):
            # Wait before authentication opens a DB session, and release only
            # after the response and dependency cleanup have completed.
            async with self.slot:
                return await self.app(scope, receive, send)
        return await self.app(scope, receive, send)
