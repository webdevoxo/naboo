from django.shortcuts import render
from .models import Doc
from django.views.generic import ListView


class DocsView(ListView):
    model = Doc
    context_object_name = 'docs'
    template_name = 'docs/index.html'