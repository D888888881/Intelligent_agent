from django.contrib import admin

from .models import ModelCatalogItem, ModelSystemConfig, UserProfile

admin.site.register(UserProfile)
admin.site.register(ModelCatalogItem)
admin.site.register(ModelSystemConfig)
