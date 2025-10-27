#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django import forms
from django.forms import widgets
from compilation.flowr_pack_models import Client, DeliverablesType


class SearchFields(forms.Form):
    start_date = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control datepicker limited',
        'placeholder': 'Start Date',
    }), required=False)

    end_date = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control datepicker limited',
        'placeholder': 'End Date'
    }), required=False)

    job = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control limited',
    }), required=False)

    client = forms.MultipleChoiceField(choices=Client.get_clients(),
                                       widget=widgets.SelectMultiple(attrs={
                                           'class': 'selectpicker',
                                           'data-width': 'auto',
                                           'data-live-search': 'true'
                                       }),
                                       required=False)

    task = forms.MultipleChoiceField(choices=DeliverablesType.get_tasks(),
                                     widget=widgets.SelectMultiple(attrs={
                                         'class': 'selectpicker',
                                         'data-width': 'auto',
                                         'data-live-search': 'true'
                                     }),
                                     required=False)

    user = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control limited',
        'max-width': '30px',
    }), required=False)
