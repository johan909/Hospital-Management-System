from django.contrib import admin
from .models import TimeSlot
# Register your models here.
from django import forms
from .models import Availability

class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ['doctor', 'date', 'start_time', 'end_time']


admin.site.register(TimeSlot)