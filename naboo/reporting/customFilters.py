from django.contrib import admin
from .models import Depts

class activeDepartements(admin.SimpleListFilter):
    title = 'Departments'
    parameter_name = 'dept'
    
    def lookups(self, request, model_admin):
        active_depts = Depts.objects.filter(is_active=True)
        return (( dept.deptid, dept.name) for dept in active_depts)
    
    def queryset(self, request, queryset):
        if not self.value():
            return queryset.filter(deptid__is_active=True)
        return queryset.filter(deptid=self.value())