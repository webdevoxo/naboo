#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django.urls import path
from . import views

app_name = 'compilation'

urlpatterns = [
    path('^$', views.index, name='index')
]