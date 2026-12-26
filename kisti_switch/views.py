from datetime import timedelta
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import KistiSwitch, DeviceUptimeSession
from .mqtt_handler import send_switch_command


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_switches(request):
    """লগইন করা ইউজারের সব সুইচের তালিকা (device_id ও password লুকানো থাকবে)"""
    switches = KistiSwitch.objects.filter(user=request.user).order_by('id')
    data = []
    for sw in switches:
        data.append({
            'id': sw.id,
            'device_name': sw.device_name,
            'is_online': sw.is_online(),
            'relay_state': sw.relay_state,
            'desired_state': sw.desired_state,
            # is_pending True হলে অ্যাপ বাটন লাল দেখাবে, False হলে সবুজ দেখাবে
            'is_pending': sw.desired_state != sw.relay_state,
        })
    return Response(data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_switch(request, switch_id):
    """পাসওয়ার্ড যাচাই করে সুইচ ON/OFF কমান্ড পাঠানো (পেন্ডিং হলে desired_state সেভ থাকবে)"""
    switch = KistiSwitch.objects.filter(id=switch_id, user=request.user).first()
    if not switch:
        return Response({'error': 'Switch not found.'}, status=status.HTTP_404_NOT_FOUND)

    password = str(request.data.get('password', ''))
    action = str(request.data.get('action', '')).upper()

    if password != switch.switch_password:
        return Response(
            {'error': 'ভুল পাসওয়ার্ড! আবার চেষ্টা করুন।'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if action not in ('ON', 'OFF'):
        return Response(
            {'error': 'Invalid action. Use ON or OFF.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    desired_on = (action == 'ON')
    switch.desired_state = desired_on
    switch.save(update_fields=['desired_state'])

    # সাথে সাথেই MQTT কমান্ড পাঠানোর চেষ্টা (অফলাইন থাকলেও পরের হার্টবিটে অটো-রিট্রাই হবে)
    sent = send_switch_command(switch.device_id, desired_on)

    return Response({
        'id': switch.id,
        'device_name': switch.device_name,
        'is_online': switch.is_online(),
        'relay_state': switch.relay_state,
        'desired_state': switch.desired_state,
        'is_pending': switch.desired_state != switch.relay_state,
        'command_sent': sent,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def switch_history(request, switch_id):
    """গত ৭ দিনের হার্টবিট সেশন (কখন অনলাইন শুরু ও কখন শেষ হয়েছে)"""
    switch = KistiSwitch.objects.filter(id=switch_id, user=request.user).first()
    if not switch:
        return Response({'error': 'Switch not found.'}, status=status.HTTP_404_NOT_FOUND)

    cutoff = timezone.now() - timedelta(days=7)
    sessions = DeviceUptimeSession.objects.filter(
        switch=switch,
        last_seen__gte=cutoff
    ).order_by('-online_since')

    data = []
    for s in sessions:
        data.append({
            'online_since': timezone.localtime(s.online_since).isoformat(),
            'last_seen': timezone.localtime(s.last_seen).isoformat(),
            'is_active': (timezone.now() - s.last_seen) <= timedelta(seconds=90),
        })

    return Response({
        'device_name': switch.device_name,
        'sessions': data,
    })