"""
ASGI config for socialmedia project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import core.routing  # your app's routing.py for websocket URLs

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialmedia.settings')

# Standard Django ASGI application for HTTP
django_asgi_app = get_asgi_application()

# Channels ASGI application for HTTP + WebSockets
application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            core.routing.websocket_urlpatterns  # WebSocket URL patterns
        )
    ),
})
