import os
import sys
from django.apps import AppConfig


class KistiSwitchConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kisti_switch'

    def ready(self):
        # migrate, collectstatic, createsuperuser ইত্যাদি management কমান্ডে MQTT চালু করবেন না
        management_cmds = {'migrate', 'makemigrations', 'collectstatic', 'createsuperuser', 'shell'}
        if any(cmd in sys.argv for cmd in management_cmds):
            return

        # লোকাল runserver-এ reloader-এর parent প্রসেস বাদ দিতে; Daphne / Gunicorn / VPS-এ চালু রাখতে
        is_runserver = 'runserver' in sys.argv
        if is_runserver and os.environ.get('RUN_MAIN') != 'true':
            return

        if os.environ.get('DISABLE_KISTI_MQTT') == '1':
            return

        from .mqtt_handler import start_kisti_mqtt
        start_kisti_mqtt()