from django.urls import path
from . import views

app_name = 'bulk_entry'

urlpatterns = [
    path('', views.index, name='index'),
    path('save/', views.save_bulk_logs, name='save_bulk_logs'),
]

