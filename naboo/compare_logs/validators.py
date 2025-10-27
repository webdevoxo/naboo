#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django.core.exceptions import ValidationError


def validate_csv(value):
    valid_ext = ['csv']
    val = value.name
    size = value.size / ( 1024 * 1024 )

    if val.split('.')[1] not in valid_ext:
        raise ValidationError("Not a csv file !")

    if size > 10:
        raise ValidationError("File size greater than allowed 10 MB limit !")