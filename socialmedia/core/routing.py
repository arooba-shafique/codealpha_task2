from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    # Example WebSocket route for chat
    re_path(r'ws/chat/(?P<username>\w+)/$', consumers.ChatConsumer.as_asgi()),
]
