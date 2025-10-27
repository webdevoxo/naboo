#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django.urls import path
from . import views


app_name = 'docs'

urlpatterns = [
    path('', views.DocsView.as_view(), name='docs')
]