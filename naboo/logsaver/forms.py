from django import forms
from django.forms import widgets
from django.forms import TextInput
from reporting.models import Clients, Sites, Jobs


class ClientForm(forms.ModelForm):
    class Meta:
        model = Clients
        fields = ['client']
        widgets = {
            'client': TextInput(attrs={
                'class': 'form-control text-center topmargined',
                'placeholder': 'NOUVEAU CLIENT'
            })
        }


class SiteForm(forms.ModelForm):
    class Meta:
        model = Sites
        fields = ['name']
        widgets = {
            'name': TextInput(attrs={
                'class': 'form-control text-center topmargined',
                'placeholder': 'NOUVEAU SITE'
            })
        }


class JobForm(forms.ModelForm):
    class Meta:
        model = Jobs
        fields = ['project', 'number', 'title']
        widgets = {
            'project': TextInput(attrs={
                'class': 'form-control text-center topmargined',
                'placeholder': 'PROJECT'
            }),

            'number': TextInput(attrs={
                'class': 'form-control text-center topmargined',
                'placeholder': 'JOB_NUMBER'
            }),

            'title': TextInput(attrs={
                'class': 'form-control text-center topmargined',
                'placeholder': 'REFERENCE'
            })
        }


class SimpleForm(forms.Form):
    date = forms.CharField(widget=widgets.TextInput(attrs={
        'placeholder': 'DATE',
        'class': 'form-control text-center datepicker'
    }),)

    end_date = forms.CharField(widget=widgets.TextInput(attrs={
        'placeholder': 'END DATE',
        'class': 'form-control text-center datepicker'
    }), )

    comment = forms.CharField(widget=widgets.Textarea(attrs={
        'placeholder': 'COMMENTS',
        'class': 'form-control',
        'rows': '5',
    }), )