"""
Admin interface for job relations with cross-database access
"""
from django.contrib import admin
from .models import JobRelation, FlowrJob


# FlowrJob admin disabled due to MariaDB 10.0.22 compatibility issues
# The old flowr_db server doesn't meet Django 5.2's minimum requirement (MariaDB 10.5+)
# FlowrJob data can still be accessed via JobRelation's cross-database methods

# @admin.register(FlowrJob)
# class FlowrJobAdmin(admin.ModelAdmin):
#     """Admin interface for Flowr jobs (read-only)"""
#     
#     list_display = ('id', 'job_number', 'name', 'status', 'state', 'creator', 'created', 'modified')
#     list_filter = ('state', 'status', 'created')
#     search_fields = ('id', 'job_number', 'name', 'creator')
#     readonly_fields = ('id', 'job_number', 'name', 'status', 'state', 'creator', 'created', 'modified')
#     
#     def has_add_permission(self, request):
#         """Flowr jobs are read-only from Django admin"""
#         return False
#     
#     def has_delete_permission(self, request, obj=None):
#         """Flowr jobs are read-only from Django admin"""
#         return False


@admin.register(JobRelation)
class JobRelationAdmin(admin.ModelAdmin):
    """Admin interface for job relations with cross-database access"""
    
    list_display = ('id', 'CLIENT', 'PROJECT', 'NUMBER', 'flowr_job_id', 'active', 
                    'flowr_status', 'owner', 'billable')
    list_filter = ('active', 'billable', 'job_updated_at')
    search_fields = ('id', 'CLIENT', 'PROJECT', 'NUMBER', 'flowr_job_id', 'code_affaire')
    readonly_fields = ('job_updated_at',)
    
    fieldsets = (
        ('Job Information', {
            'fields': ('CLIENT', 'PROJECT', 'NUMBER', 'TITLE')
        }),
        ('Flowr Database Mapping', {
            'fields': ('flowr_job_id', 'flowr_user_id', 'active'),
            'description': 'Mapping to flowr_db.job and flowr_db.users tables'
        }),
        ('Job Details', {
            'fields': ('idx', 'deptid', 'SENT', 'code_affaire', 'est_time', 
                      'quote_issuer', 'billable'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('job_updated_at',),
            'classes': ('collapse',)
        }),
    )
    
    def flowr_status(self, obj):
        """Display flowr job status"""
        if obj.flowr_job_id:
            flowr_data = obj.flowr_job
            if flowr_data:
                state_text = "Active" if flowr_data.get('state') == 1 else "Inactive"
                status = flowr_data.get('status', 'N/A')
                return f"{state_text} - {status}"
            return "⚠️ Not Found in Flowr DB"
        return "❌ No Mapping"
    flowr_status.short_description = 'Flowr Status'
    
    def owner(self, obj):
        """Display job owner info"""
        # Try to get Django owner first (via user mapping)
        django_owner = obj.get_django_owner_info()
        if django_owner:
            return f"👤 {django_owner['username']} (Django ID: {django_owner['id']})"
        
        # Fall back to flowr creator
        flowr_creator = obj.get_flowr_creator_info()
        if flowr_creator:
            return f"🔗 {flowr_creator['username']} (Flowr ID: {flowr_creator['id']}) - Not mapped"
        
        return "❓ No creator info"
    owner.short_description = 'Owner'
    
    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs

