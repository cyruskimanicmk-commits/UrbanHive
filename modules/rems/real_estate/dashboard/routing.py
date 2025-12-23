"""
WebSocket routing configuration for Channels.
"""
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r"ws/dashboard/kpis/$", consumers.KPIConsumer.as_asgi()),
]

