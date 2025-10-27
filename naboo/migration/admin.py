from django.contrib import admin
# from .models import (Client, InterfaceField, InterfaceTab, InputField,
#                      JdfField, MappingType, SettingsTable, JobNumber, Values)


# class ClientAdmin(admin.ModelAdmin):
#     list_display = ('name', 'path')
    
# admin.site.register(Client, ClientAdmin)
# admin.site.register(MappingType)

# class InputFieldAdmin(admin.ModelAdmin):
#     list_display = ('mapping', 'name')

# admin.site.register(InputField, InputFieldAdmin)

# admin.site.register(InterfaceField)
# admin.site.register(InterfaceTab)
# admin.site.register(JdfField)

# class SettingsTableAdmin(admin.ModelAdmin):
#     list_display = ('client', 'input_field', 'interface_field',
#                     'interface_tab', 'jdf_field')
#     list_filter = ('client', 'interface_tab')
#     search_fields = ('client__name',)

# admin.site.register(SettingsTable, SettingsTableAdmin)

# admin.site.register(JobNumber)

# class ValuesAdmin(admin.ModelAdmin):
#     list_display = ('value', 'job', 'client', 'fieldname', 'tabname',
#                     'from_xml_field')
    
#     def job(self, obj):
#         return obj.job.number
    
#     def client(self, obj):
#         return obj.settings.client.name
    
#     def fieldname(self, obj):
#         return  obj.settings.interface_field.name
    
#     def tabname(self, obj):
#         return  obj.settings.interface_tab.name
    
#     def from_xml_field(self, obj):
#         if obj.settings.input_field is not None:
#             return obj.settings.input_field.name
#         else:
#             return '-'
    
# admin.site.register(Values, ValuesAdmin)