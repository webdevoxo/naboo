#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django.urls import path
from . import views


app_name = 'import_ttx'

urlpatterns = [
    path('', views.generate, name='generate'),
    path('ratio', views.edition_file, name='edition_file')
]