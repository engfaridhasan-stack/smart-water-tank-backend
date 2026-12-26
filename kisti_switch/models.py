from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class KistiSwitch(models.Model):
    device_id = models.CharField(max_length=50, unique=True)  # যেমন: EC800M_0001
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='kisti_switches'
    )
    device_name = models.CharField(max_length=100)  # যেমন: Main Switch / Motor
    switch_password = models.CharField(max_length=255)  # অ্যাডমিন প্যানেল থেকে সেট/পরিবর্তন হবে
    relay_state = models.BooleanField(default=False)    # ডিভাইসের আসল বর্তমান অবস্থা (status থেকে আসে)
    desired_state = models.BooleanField(default=False)  # ইউজার অ্যাপ থেকে যেটা চেয়েছে (পেন্ডিং থাকলে আলাদা হবে)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_online(self):
        if not self.last_heartbeat:
            return False
        # হার্টবিট প্রতি ৩০ সেকেন্ডে আসে, ৯০ সেকেন্ডের মধ্যে না এলে Offline
        return (timezone.now() - self.last_heartbeat) <= timedelta(seconds=90)

    def __str__(self):
        return f"{self.device_name} ({self.device_id})"


class DeviceUptimeSession(models.Model):
    """ডিভাইসটি কখন অনলাইন (heartbeat শুরু) ও কখন অফলাইন (heartbeat শেষ) হয়েছে তার ৭ দিনের হিসাব"""
    switch = models.ForeignKey(
        KistiSwitch,
        on_delete=models.CASCADE,
        related_name='uptime_sessions'
    )
    online_since = models.DateTimeField()  # কখন হার্টবিট শুরু হলো
    last_seen = models.DateTimeField()     # কখন সর্বশেষ হার্টবিট পাওয়া গেল (শেষ সময়)

    class Meta:
        ordering = ['-online_since']

    def __str__(self):
        return f"{self.switch.device_id}: {self.online_since} -> {self.last_seen}"