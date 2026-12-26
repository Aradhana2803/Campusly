from django.urls import path

from . import views

app_name = 'inbox'

urlpatterns = [
    path('messages/', views.conversation_list, name='list'),
    path('messages/new/<int:post_pk>/', views.start, name='start'),
    path('messages/<int:pk>/', views.thread, name='thread'),
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:pk>/open/', views.open_notification, name='open'),
    path('notifications/read-all/', views.read_all, name='read_all'),
]
