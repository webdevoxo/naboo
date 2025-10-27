from .models import Deptusers, Depts

def deactivate(modeladmin, request, queryset):
    queryset.update(is_active=False)
deactivate.short_description = "Désactivation à la volée"

def activate(modeladmin, request, queryset):
    queryset.update(is_active=True)
activate.short_description = "Activation à la volée"

def assignToAllRoles(modeladmin, request, queryset):
    activeDepts = Depts.objects.filter(is_active=True)
    for dept_row in activeDepts:
        if not dept_row.name:
            continue
        for query_row in queryset:
            DeptUsers = Deptusers()
            found = Deptusers.objects.filter(deptid=dept_row.deptid, user=query_row.user).first()
            if found:
                continue
            DeptUsers.deptid = Depts.objects.filter(deptid=dept_row.deptid).first()
            DeptUsers.user = query_row.user
            DeptUsers.save()
        
assignToAllRoles.short_description = "Assign to All Depts/Roles"