# !/usr/bin/env python3
# -*- coding: utf-8 -*-
# Author: Rambarun Komaljeet
# --------------------------------
from django.urls import path, re_path
from . import views

from django.contrib.auth.decorators import login_required

app_name = 'reporting'

urlpatterns = [
    # Static paths should not use regex symbols like '^' or '$'.
    path('reports/', views.report_index, name='reports'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('login_user/', views.login_user, name='login_main'),
    path('gsi/', views.google_signin, name='google_signin'),

    # This is a specific path for ACME challenge validation and should be
    # treated as a static path, not a regex.
    path('.well-known/acme-challenge/-tDwbsr1UH3PpdJxrFFPdm3vcHZXVE7iAqrjc7YzqVQ/', views.ssl, name='ssl'),

    # For optional path parts and regex, use re_path().
    # Note: the original `^(?P<make_csv>(csv))$` is likely a fallback to views.report_index
    # and is better handled with an optional parameter.
    re_path(r'^(?P<make_csv>csv)?/$', views.report_index, name='csv'),

    # The default path to land on.
    path('', views.back_to_reports, name='check_auth'),

    # For paths that require regular expressions for dynamic parts, use re_path()
    # and provide a clean regex.
    # A cleaner way is to use a path converter for 'pk'.
    path('update_logs/<str:pk>/', login_required(views.UpdateLog.as_view()), name='updatelog'),
    path('deletelog/<str:pk>/', login_required(views.DeleteLog.as_view()), name='deletelog'),
]
