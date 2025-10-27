from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import UserMapping


class UserMappingInline(admin.StackedInline):
    """Inline pour afficher le mapping flowr dans la page d'édition d'un user"""
    model = UserMapping
    can_delete = True
    verbose_name_plural = 'Flowr Mapping'
    extra = 0
    fields = ('flowr_user_id', 'flowr_username', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


class UserMappingAdmin(admin.ModelAdmin):
    """Admin dédié pour gérer les mappings"""
    list_display = ('django_username', 'flowr_user_id', 'flowr_username', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user__username', 'flowr_username', 'flowr_user_id')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('user__username',)
    
    def django_username(self, obj):
        return obj.user.username
    django_username.short_description = 'Django Username'
    django_username.admin_order_field = 'user__username'


# Register the UserMapping admin
admin.site.register(UserMapping, UserMappingAdmin)


# Étendre l'admin User pour afficher le flowr_user_id
class CustomUserAdmin(BaseUserAdmin):
    """User admin personnalisé avec les infos flowr"""
    inlines = (UserMappingInline,)
    
    def flowr_user_id(self, obj):
        try:
            return obj.flowr_mapping.flowr_user_id
        except UserMapping.DoesNotExist:
            return '-'
    flowr_user_id.short_description = 'Flowr User ID'
    
    # Ajouter la colonne flowr_user_id dans la liste
    list_display = BaseUserAdmin.list_display + ('flowr_user_id',)


# Unregister the original User admin and register the custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)



