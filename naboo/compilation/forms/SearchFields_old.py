#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django import forms
from django.forms import widgets


class SearchFields(forms.Form):
    start_date = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control datepicker limited',
        'placeholder': 'Start Date'
    }), required=False)

    end_date = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control datepicker limited',
        'placeholder': 'End Date'
    }), required=False)

    job = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control limited',
    }), required=False)

    client = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control limited',
    }), required=False)

    #  choices for task dropdown field
    tasks = (('Exe', 'Exe'),
             ('Repro', 'Repro'),
             ('Image', 'Image'),
             ('Generic', 'Generic'),
             ('D3d', 'D3d'),
             ('Optimisation', 'Optimsation'),
             ('Prepa', 'Prepa'),
             ('Saisie', 'Saisie'),
             ('Facturation', 'Facturation'),
             ('Pack', 'Pack'))

    task = forms.MultipleChoiceField(choices=tasks,
                                     widget=widgets.SelectMultiple(attrs={
                                         'class': 'selectpicker',
                                         'data-width': 'auto'
                                     }),
                                     required=False)

    user = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control limited',
        'max-width': '30px',
    }), required=False)
