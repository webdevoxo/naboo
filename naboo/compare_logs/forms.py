#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django import forms
from .validators import validate_csv


class TtxForm(forms.Form):
    csv = forms.FileField(validators=[validate_csv])