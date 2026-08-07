from django import forms
from datetime import timedelta, datetime
from .models import MedicalReport, Patient, Doctor, DoctorAvailability, Appointment, Availability


class MedicalReportForm(forms.ModelForm):
    class Meta:
        model = MedicalReport
        fields = ['report_file', 'description']


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['name', 'age', 'profile_picture']

class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ['name', 'specialization', 'profile_picture']


class AvailabilityForm(forms.Form):
    doctor = forms.ModelChoiceField(queryset=Doctor.objects.all())
    date = forms.DateField(widget=forms.SelectDateWidget)
    start_hour = forms.TimeField(label='Start Time')
    end_hour = forms.TimeField(label='End Time')

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_hour')
        end = cleaned.get('end_hour')
        if start and end and start >= end:
            raise forms.ValidationError("End time must be after start time.")
        return cleaned



class AppointmentForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=True
    )

    slot = forms.ModelChoiceField(
        queryset=Availability.objects.none(),  # Filtered dynamically
        empty_label="Select a time slot",
        required=True
    )

    class Meta:
        model = Appointment
        fields = ['doctor', 'date', 'slot']

    def __init__(self, *args, **kwargs):
        doctor = kwargs.pop('doctor', None)
        date = kwargs.pop('date', None)
        super().__init__(*args, **kwargs)
        if doctor and date:
            # Filter availabilities for that doctor and date that are NOT yet booked
            booked_availabilities = Appointment.objects.filter(
                doctor=doctor,
                availability__date=date
            ).values_list('availability_id', flat=True)

            self.fields['slot'].queryset = Availability.objects.filter(
                doctor=doctor,
                date=date
            ).exclude(id__in=booked_availabilities)