import os
from django.apps import AppConfig


class KistiSwitchConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kisti_switch'

    def ready(self):
        # লোকাল runserver-এ reloader-এর প্রথম প্রসেস বাদ দিতে, আর Render/Daphne-তে চালু রাখতে
        if os.environ.get('RUN_MAIN') == 'true' or os.environ.get('RENDER') or os.environ.get('PORT'):
            from .mqtt_handler import start_kisti_mqtt
            start_kisti_mqtt()