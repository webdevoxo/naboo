from django.contrib import admin
from . import models

# Register your models here.

class HolidayDatesAdmin(admin.ModelAdmin):
    list_display = ('holiday_date', 'minutes', 'get_actual_hours')
    fields = ('holiday_date', 'minutes')
    
    def get_actual_hours(self, obj):
        """Display the actual hours that will be logged"""
        if obj.minutes > 0:
            return f"{obj.minutes} minutes"
        else:
            return "8 hours (default)"
    get_actual_hours.short_description = 'Time to log'

admin.site.register(models.HolidayDates, HolidayDatesAdmin)