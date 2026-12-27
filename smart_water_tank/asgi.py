import os
import django
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smart_water_tank.settings')
django.setup()

from channels.routing import ProtocolTypeRouter, URLRouter
from water_tank.middleware import JwtAuthMiddleware
import water_tank.routing

application = ProtocolTypeRouter({
    'http': get_asgi_application(),
    'websocket': JwtAuthMiddleware(
        URLRouter(
            water_tank.routing.websocket_urlpatterns
        )
    ),
})