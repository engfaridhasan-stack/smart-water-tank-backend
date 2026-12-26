import os
from django.apps import AppConfig


class KistiSwitchConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kisti_switch'

    def ready(self):
        # runserver-এর reloader-এ যেন দুবার চালু না হয়, তাই RUN_MAIN চেক করা হচ্ছে
        if os.environ.get('RUN_MAIN') == 'true':
            from .mqtt_handler import start_kisti_mqtt
            start_kisti_mqtt()