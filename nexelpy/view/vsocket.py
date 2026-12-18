from .headTagAnalyzer import HeadTagAnalyzer
from .vapi import Vapi
from .webSocket import WebSocket


class Vsocket(WebSocket, Vapi):
    def __init__(self, file=None):
        Vapi.__init__(self, file=file)
        self._init_socket_state(file=file)

    def RESPONSE(self, status_code=200, status_message="", **data):
        HeadTagAnalyzer(self.headTag).analyze()
        return {
            **data,
            "QE_links_header": self.headTag.content,
            "view": self.bodyTag.content,
            "status_message": status_message,
        }
