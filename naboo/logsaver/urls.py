#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Author: Rambarun Komaljeet
# --------------------------------
from django.urls import path
from . import views

app_name = 'logsaver'

urlpatterns = [
    # The root URL for this app is an empty string, not '^$'.
    path('', views.index, name='index'),
    path('getprojects/', views.get_projects, name='get_projects'),
    path('getrefs/', views.get_refs, name='get_refs'),
    path('getjobs/', views.get_jobs, name='get_jobs'),
    path('getjobbyref/', views.get_job_by_ref, name='get_job_by_ref'),
    path('getrefbyjob/', views.get_ref_by_job, name='get_ref_by_job'),
    path('getcostcats/', views.get_cost_cat, name='get_cost_cats'),
    path('checkdata/', views.check_data, name='check_data'),
    path('getsite/', views.get_site, name='get_site'),
    path('save/', views.save_logs, name='save_logs'),
    path('fetch/', views.fetch, name='fetch'),
    path('create/', views.create_job, name='create_job'),
    path('createclient/', views.create_client, name='create_client'),
    path('createsite/', views.create_site, name='create_site'),
    path('linksite/', views.assign_site, name='assign_site'),
    # path('bulk/', views.bulk_timesheet_entry, name='bulk_entry'),  # Déplacé vers bulk_entry app
]
