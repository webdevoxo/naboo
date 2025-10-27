from django.db import models
from . import ( Client, InputField, InterfaceField, InterfaceTab, JdfField )


class SettingsTable(models.Model):
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    input_field = models.ForeignKey(InputField, blank=True, null=True, on_delete=models.PROTECT)
    interface_field = models.ForeignKey(InterfaceField, on_delete=models.PROTECT)
    interface_tab = models.ForeignKey(InterfaceTab, on_delete=models.PROTECT)
    jdf_field = models.ForeignKey(JdfField, null=True, blank=True, on_delete=models.PROTECT)
    
    
    def __str__(self):
        ret_val = "{client} {input} {interfacefield} {interfacetab}"
        
        if self.input_field is not None:
            return ret_val.format(client=self.client.name,
                                  input=self.input_field.name,
                                  interfacefield=self.interface_field.name,
                                  interfacetab=self.interface_tab.name)
    
        return ret_val.format(client=self.client.name,
                              input='',
                              interfacefield=self.interface_field.name,
                              interfacetab=self.interface_tab.name)