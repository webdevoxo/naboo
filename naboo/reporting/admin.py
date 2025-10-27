from django.contrib import admin
from . import models
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from . import customActions, customFilters


class UserAdmin(BaseUserAdmin):
    actions = [customActions.deactivate, customActions.activate]
    list_display = ('username', 'last_login', 'is_superuser', 'is_active', 'is_staff', 'first_name', 'last_name')
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    
    def get_actions(self, request):
        actions = super().get_actions(request)
        if request.user.username[0].upper() != 'J':
            if 'delete_selected' in actions:
                del actions['delete_selected']
        return actions
    
class JoblogsAdmin(admin.ModelAdmin):
    search_fields = ['user', 'start', 'number', 'project', 'client', 'bt']
    list_filter = (customFilters.activeDepartements,)
    list_display = ('start', 'end_date', 'deptid', 'number', 'user', 'bt')
    list_per_page = 20

class JobsAdmin(admin.ModelAdmin):
    search_fields = ['project', 'number', 'client']
    list_display = ('client', 'project', 'number', 'active')
    list_filter = ('active',)
    list_per_page = 20

class HourlyAdmin(admin.ModelAdmin):
    search_fields = ['deptuser__user']
    fields = ['hours', 'deptuser']
    list_per_page = 20

class ProjectsAdmin(admin.ModelAdmin):
    search_fields = ('project', 'client')
    list_display = ('client', 'project', 'active')
    fields = ['client', 'project', 'active']
    list_filter = ('active', 'client')
    list_per_page = 20

class DeptUsersAdmin(admin.ModelAdmin):
    search_fields = ['user__username', 'deptid__name']
    list_display = ('user', 'deptid')
    list_filter = (customFilters.activeDepartements, 'user__is_active')
    list_per_page = 20
    actions = [customActions.assignToAllRoles]

class DeptsAdmin(admin.ModelAdmin):
    search_fields = ['name']
    list_display = ('name', 'is_active')
    list_filter = ('is_active', )
    actions = [customActions.deactivate, customActions.activate]
    list_per_page = 20
    
    def get_actions(self, request):
        actions = super().get_actions(request)
        if request.user.username[0].upper() != 'J':
            if 'delete_selected' in actions:
                del actions['delete_selected']
        return actions

class CostcatsAdmin(admin.ModelAdmin):
    fields = ['deptid', 'client', 'code', 'name_jc', 'active']
    list_filter = ('active', customFilters.activeDepartements,)
    list_display = ('name', 'client', 'active', 'deptid')
    search_fields = ['deptid__name', 'name']
    list_per_page = 20

class UserCompanyAdmin(admin.ModelAdmin):
    list_filter = ('company',)
    list_display = ('user', 'company')
    search_fields = ('user__username', 'company__name')
    list_per_page = 20

class ClientAdmin(admin.ModelAdmin):
    list_filter = ('active', )
    search_fields = ('client',)
    list_per_page = 20

admin.site.unregister(User)
admin.site.register(User, UserAdmin)

admin.site.register(models.Joblogs, JoblogsAdmin)
admin.site.register(models.Jobs, JobsAdmin)
# admin.site.register(models.Hourly, HourlyAdmin)
admin.site.register(models.Deptusers, DeptUsersAdmin)
admin.site.register(models.Depts, DeptsAdmin)
admin.site.register(models.Costcats, CostcatsAdmin)
admin.site.register(models.Company)
admin.site.register(models.UserCompany, UserCompanyAdmin)
admin.site.register(models.Projects, ProjectsAdmin)
admin.site.register(models.Clients, ClientAdmin)