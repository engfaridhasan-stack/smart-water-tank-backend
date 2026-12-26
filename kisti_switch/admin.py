from django.contrib import admin
from .models import KistiSwitch, DeviceUptimeSession


@admin.register(KistiSwitch)
class KistiSwitchAdmin(admin.ModelAdmin):
    list_display = ('device_id', 'device_name', 'user', 'relay_state', 'is_online', 'last_heartbeat')
    search_fields = ('device_id', 'device_name', 'user__username')
    list_filter = ('relay_state',)


@admin.register(DeviceUptimeSession)
class DeviceUptimeSessionAdmin(admin.ModelAdmin):
    list_display = ('switch', 'online_since', 'last_seen')
    list_filter = ('switch',)
    ordering = ('-online_since',)