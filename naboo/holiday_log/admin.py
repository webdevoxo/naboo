from django.contrib import admin
from . import models

# Register your models here.

# class HolidayDatesAdmin(admin.ModelAdmin):
    # readonly_fields = ('holiday_date', )

admin.site.register(models.HolidayDates)