from django.urls import path
from . import views

urlpatterns = [
    path('switches/', views.my_switches, name='kisti_my_switches'),
    path('switches/<int:switch_id>/toggle/', views.toggle_switch, name='kisti_toggle_switch'),
    path('switches/<int:switch_id>/history/', views.switch_history, name='kisti_switch_history'),
]