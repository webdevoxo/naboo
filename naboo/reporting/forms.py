#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django import forms
from django.forms import widgets
from .models import Depts, Joblogs, UserCompany, Deptusers, Company, Jobs
from django.db.models import Q
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from compare_logs.models import Users


# Get depts where name is not 'Global'.
# Move query into function to avoid running at import time
def get_depts():
    """Lazy load departments to avoid queries at import time"""
    depts = Depts.objects.filter(~Q(name='Global')).filter(~Q(name=''))
    return [(i.name, i.name) for i in depts]


def get_teams():
    return [(i, i) for i in Users.get_primary_team()]


def get_issuers():
    return [(i['quote_issuer'], i['quote_issuer']) for i in Jobs.get_quote_issuers()]


class IssuerSelectForm(forms.Form):
    quote_issuer = forms.MultipleChoiceField(choices=[],  # Initial empty choices
                                             widget=widgets.SelectMultiple(attrs={
                                                'class': 'selectpicker',
                                                'title': 'Quote Issuer',
                                                'data-live-search': 'true',
                                                'data-width': "100px"
                                            }))
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['quote_issuer'].choices = get_issuers()


class HeaderSelectForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].choices = get_depts()
    
    name = forms.MultipleChoiceField(choices=[],
                                     widget=widgets.SelectMultiple(attrs={
                                         'class': 'selectpicker',
                                         'title': 'Départements',
                                         'data-live-search': 'true',
                                         'data-width': "100px"
                                     }))

    class Meta:
        model = Depts
        fields = ['name']


class CompanySelectForm(forms.ModelForm):
    company = forms.MultipleChoiceField(choices=[],  # Initial empty choices
                                     widget=widgets.SelectMultiple(attrs={
                                         'class': 'selectpicker',
                                         'title': 'Société',
                                         'data-live-search': 'true',
                                         'data-width': "100px",
                                     }))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['company'].choices = Company.get_dropdown_data()

    class Meta:
        model = Company
        fields = ['company']


class TeamSelectForm(forms.Form):
    team = forms.MultipleChoiceField(choices=(),
                                     widget=widgets.SelectMultiple(attrs={
                                         'class': 'selectpicker',
                                         'title': 'Équipes',
                                         'data-width': "100px",
                                         'data-live-search': 'true',
                                     }))


class HeaderForm(forms.Form):
    projet = forms.CharField(max_length=500, required=False,
                             widget=widgets.TextInput(attrs={
                                 'placeholder': 'PROJECT',
                                 'class': 'form-control text-center'
                             }))

    client = forms.CharField(max_length=500, required=False,
                             widget=widgets.TextInput(attrs={
                                 'placeholder': 'CLIENT',
                                 'class': 'form-control text-center'
                             }))

    user = forms.CharField(max_length=500, required=False,
                           widget=widgets.TextInput(attrs={
                               'placeholder': 'USER',
                               'class': 'form-control text-center'
                           }))

    category = forms.CharField(max_length=500, required=False,
                           widget=widgets.TextInput(attrs={
                               'placeholder': 'CATEGORY',
                               'class': 'form-control text-center'
                           }))

    version = forms.CharField(max_length=500, required=False,
                               widget=widgets.TextInput(attrs={
                                   'placeholder': 'VERSION',
                                   'class': 'form-control text-center'
                               }))

    job = forms.CharField(max_length=500, required=False,
                          widget=widgets.TextInput(attrs={
                              'placeholder': 'JOB',
                              'class': 'form-control text-center'
                          }))

    référence = forms.CharField(max_length=500, required=False,
                                widget=widgets.TextInput(attrs={
                                    'placeholder': 'RÉFÉRENCE',
                                    'class': 'form-control text-center'
                                }))

    start = forms.CharField(max_length=500,
                            widget=widgets.TextInput(attrs={
                                'placeholder': 'START',
                                'class': 'form-control text-center datepicker'
                            }))

    end = forms.CharField(max_length=500,
                          widget=widgets.TextInput(attrs={
                              'placeholder': 'END',
                              'class': 'form-control text-center datepicker'
                          }))

    code_affaire = forms.CharField(max_length=255, required=False,
                                   widget=widgets.TextInput(attrs={
                                        'placeholder': 'Code Affaire',
                                        'class': 'form-control text-center'
                                    }))

class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username']

        widgets = {
            'username': widgets.TextInput(attrs={
                'class': 'form-control',
            }),

            'password1': widgets.PasswordInput(attrs={
                'class': 'form-control',
            })
        }

        help_texts = {
            'username': '',
        }

    def clean_username(self):
        username = self.cleaned_data['username'].upper()
        return username


class LogInForm(forms.Form):
    username = forms.CharField(widget=widgets.TextInput(attrs={
                                   'placeholder': 'USERNAME',
                                   'class': 'form-control text-center'
                               }))

    password = forms.CharField(widget=widgets.PasswordInput(attrs={
        'placeholder': 'PASSWORD',
        'class': 'form-control text-center'
    }))

class UpdateLogForm(forms.ModelForm):
    class Meta:
        model = Joblogs
        fields = ['start', 'end_date', 'description', 'bt']
        widgets = {
            'bt' : forms.widgets.TextInput(attrs={
                'pattern': '[0-9]{2}:[0-9]{2}',
                'placeholder': '00:00',
                'class': 'form-control',
                'required' : ''
            }),
            'start' : forms.widgets.TextInput(attrs={
                'pattern' : r'[\d]{4}-[\d]{2}-[\d]{2} [\d]{2}:[\d]{2}:[\d]{2}',
                'placeholder': '0000-00-00 00:00',
                'class': 'form-control',
                'required': ''
            }),
            'end_date': forms.widgets.TextInput(attrs={
                'pattern': r'[\d]{4}-[\d]{2}-[\d]{2} [\d]{2}:[\d]{2}:[\d]{2}',
                'placeholder': '0000-00-00 00:00',
                'class': 'form-control',
                'required': ''
            }),
            'description': forms.widgets.Textarea(attrs={
                'class': 'form-control',
                'rows': 2
            })
        }


class UserCompanyForm(forms.ModelForm):
    class Meta:
        model = UserCompany
        fields = ['company']
        widgets = {
            'company': forms.widgets.Select(attrs={
                'class': 'form-control',
            }),
        }


class DeptUserForm(forms.ModelForm):
    class Meta:
        model = Deptusers
        fields = ['deptid']
        widgets = {
            'deptid': forms.widgets.SelectMultiple(attrs={
                'class': 'selectpicker',
            })
        }
