from django.contrib import admin

from .models import Follow, Prompt


admin.site.register(Prompt)
admin.site.register(Follow)

# Register your models here.
