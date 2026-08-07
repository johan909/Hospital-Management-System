from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model, authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.apps import apps
from .models import MedicalReport
from .forms import MedicalReportForm
from django.core.exceptions import PermissionDenied
from .forms import PatientProfileForm, DoctorProfileForm
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Doctor, Patient, Login, MedicalReport
from .forms import AvailabilityForm
from .models import DoctorAvailability
from datetime import datetime, timedelta
from .models import Availability
from .models import Appointment
from datetime import date
from django.utils.dateparse import parse_date
from django.contrib.admin.views.decorators import staff_member_required
from .forms import AppointmentForm
from django.http import HttpResponseForbidden
from .models import TimeSlot
from groq import Groq

import os
import pydicom
import numpy as np
from PIL import Image
from django.core.files.base import ContentFile
from io import BytesIO
from dotenv import load_dotenv

load_dotenv()
from django.conf import settings
from .models import MedicalReport





def convert_dicom_to_png(dcm_file):
    ds = pydicom.dcmread(dcm_file)
    pixel_array = ds.pixel_array
    image = Image.fromarray(pixel_array).convert('L')  # grayscale
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return ContentFile(buffer.getvalue(), name=os.path.splitext(dcm_file.name)[0] + ".png")

@login_required
def ai_analyze_report(request):
    # For now, just render a page. Later you can add AI logic here.
    patient = request.user.patient

    # Get all report descriptions for this patient
    reports = MedicalReport.objects.filter(patient=patient)

    text_data = "\n".join([r.description for r in reports if r.description])

    if not text_data:
        summary = "No medical reports available to summarize."
    else:
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a medical report summarizer."},
                {"role": "user", "content": f"Summarize the following medical reports:\n{text_data}"}
            ],
            max_tokens=250
        )

        summary = response.choices[0].message.content

    return render(request, "ai_analyze_report.html", {"summary": summary})
    

@login_required
def manage_doctors(request):
    Doctor = apps.get_model('myapp', 'Doctor')

    if request.user.user_type != 'Admin':
        return redirect('login')

    query = request.GET.get('q', '')
    doctor_list = Doctor.objects.all()

    if query:
        doctor_list = doctor_list.filter(Q(name__icontains=query) | Q(specialization__icontains=query))

    paginator = Paginator(doctor_list, 5)  # Show 5 doctors per page
    page_number = request.GET.get('page')
    doctors = paginator.get_page(page_number)

    return render(request, 'manage_doctors.html', {'doctors': doctors, 'query': query})

Login = get_user_model()

def get_models():
    Patient = apps.get_model('myapp', 'Patient')
    Doctor = apps.get_model('myapp', 'Doctor')
    return Patient, Doctor

def home(request):
    return render(request, 'home.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if user.user_type == 'doctor':
                return redirect('doctor_dashboard')
            elif user.user_type == 'patient':
                return redirect('patient_dashboard')
            elif user.user_type == 'Admin':
                return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid credentials.")
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    messages.info(request, "Logged out successfully.")
    return redirect('login')


def register_doctor(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        name = request.POST['name']
        specialization = request.POST['specialization']
        profile_picture = request.FILES.get('profile_picture')

        if not profile_picture:
            messages.error(request, "Profile picture is required.")
            return redirect('register_doctor')

        if Login.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('register_doctor')

        user = Login.objects.create_user(
            username=username,
            password=password,
            user_type='doctor',
            view_password=password
        )

        Doctor.objects.create(
            user=user,
            name=name,
            specialization=specialization,
            profile_picture=profile_picture
        )

        messages.success(request, "Doctor registered successfully. You can now log in.")
        return redirect('login')

    return render(request, 'register_doctor.html')

def register_patient(request):
    Patient, Doctor = get_models()

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        name = request.POST.get('name', '').strip()
        age = request.POST.get('age', '').strip()

        if not all([username, password, name, age]):
            messages.error(request, "All fields are required.")
            return render(request, 'register_patient.html')

        if not age.isdigit():
            messages.error(request, "Age must be a number.")
            return render(request, 'register_patient.html')

        if Login.objects.filter(username=username).exists():
            messages.error(request, "Username already taken.")
            return render(request, 'register_patient.html')

        user = Login.objects.create_user(
            username=username,
            password=password,
            user_type='patient',
            view_password=password
        )

        Patient.objects.create(
            user=user,
            name=name,
            age=int(age)
        )

        messages.success(request, "Patient registered successfully.")
        return redirect('login')

    return render(request, 'register_patient.html')

def ad(request):
    if not Login.objects.filter(username='admin').exists():
        Login.objects.create_superuser(
            username='admin',
            email='admin@gmail.com',
            password='1234',
            user_type='Admin',
            view_password='1234'
        )
        messages.success(request, "Admin created.")
    else:
        messages.info(request, "Admin already exists.")
    return redirect('home')

@login_required
def admin_dashboard(request):
    if request.user.user_type != 'Admin':
        return redirect('login')
    return render(request, 'admin_dashboard.html')

@login_required
def doctor_dashboard(request):
    if request.user.user_type != 'doctor':
        return redirect('login')

    Doctor = apps.get_model('myapp', 'Doctor')
    try:
        doctor = Doctor.objects.get(user=request.user)
    except Doctor.DoesNotExist:
        messages.error(request, "Doctor profile not found.")
        return redirect('register_doctor')  # or create a page to complete the profile

    return render(request, 'doctor_dashboard.html', {'doctor': doctor})


@login_required
def patient_dashboard(request):
    if request.user.user_type != 'patient':
        return redirect('login')
    Patient = apps.get_model('myapp', 'Patient')
    patient = Patient.objects.get(user=request.user)
    return render(request, 'patient_dashboard.html', {'patient': patient})


@login_required
def manage_users(request):
    Patient, Doctor = get_models()

    if request.user.user_type != 'Admin':
        return redirect('login')
    doctors = Doctor.objects.all()
    patients = Patient.objects.all()
    return render(request, 'manage_users.html', {'doctors': doctors, 'patients': patients})



@login_required
def upload_report(request):
    Patient = apps.get_model('myapp', 'Patient')
    Doctor = apps.get_model('myapp', 'Doctor')

    if request.user.user_type != 'doctor':
        raise PermissionDenied("Only doctors can upload reports.")

    try:
        doctor = Doctor.objects.get(user=request.user)
    except Doctor.DoesNotExist:
        messages.error(request, "Doctor profile not found.")
        return redirect('home')

    if request.method == 'POST':
        patient_id = request.POST.get('patient')
        description = request.POST.get('description')
        uploaded_file = request.FILES.get('report_file')

        if not all([patient_id, uploaded_file]):
            messages.error(request, "Patient and report file are required.")
            return redirect('upload_report')

        try:
            patient = Patient.objects.get(id=patient_id)
        except Patient.DoesNotExist:
            messages.error(request, "Patient not found.")
            return redirect('upload_report')

        # Handle DICOM file conversion
        if uploaded_file.name.lower().endswith('.dcm'):
            converted_file = convert_dicom_to_png(uploaded_file)
            if not converted_file:
                messages.error(request, "Failed to process DICOM file.")
                return redirect('upload_report')
            uploaded_file = converted_file

        MedicalReport.objects.create(
            patient=patient,
            doctor=doctor,
            description=description,
            report_file=uploaded_file
        )

        messages.success(request, "Report uploaded successfully.")
        return redirect('upload_report')

    patients = Patient.objects.all()
    return render(request, 'upload_report.html', {'patients': patients})


@login_required
def view_reports(request):
    Patient = apps.get_model('myapp', 'Patient')
    Doctor = apps.get_model('myapp', 'Doctor')

    sort_by = request.GET.get('sort_by', 'uploaded_at')
    order = request.GET.get('order', 'desc')
    search_query = request.GET.get('search', '')

    reports = MedicalReport.objects.all()

    if request.user.user_type == 'patient':
        try:
            patient = Patient.objects.get(user=request.user)
            reports = reports.filter(patient=patient)
        except Patient.DoesNotExist:
            reports = MedicalReport.objects.none()

    elif request.user.user_type == 'doctor':
        try:
            doctor = Doctor.objects.get(user=request.user)
            patient_ids = Patient.objects.values_list('id', flat=True)
            reports = reports.filter(doctor=doctor)
        except Doctor.DoesNotExist:
            reports = MedicalReport.objects.none()

    if search_query:
        reports = reports.filter(description__icontains=search_query)

    if order == 'desc':
        reports = reports.order_by(f'-{sort_by}')
    else:
        reports = reports.order_by(sort_by)

    return render(request, 'view_reports.html', {
        'reports': reports,
        'sort_by': sort_by,
        'order': order,
        'search_query': search_query,
    })

@login_required
def edit_profile(request):
    Patient = apps.get_model('myapp', 'Patient')

    if request.user.user_type == 'Admin':
        patient_id = request.GET.get('id')
        try:
            patient = Patient.objects.get(id=patient_id)
        except Patient.DoesNotExist:
            messages.error(request, "Patient not found.")
            return redirect('manage_patients')
    else:
        try:
            patient = Patient.objects.get(user=request.user)
        except Patient.DoesNotExist:
            messages.error(request, "Patient profile does not exist.")
            return redirect('home')

    if request.method == 'POST':
        form = PatientProfileForm(request.POST, request.FILES, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            if request.user.user_type == 'Admin':
                return redirect('manage_patients')
            else:
                return redirect('patient_dashboard')
    else:
        form = PatientProfileForm(instance=patient)

    return render(request, 'edit_profile.html', {'form': form, 'patient': patient})


@login_required
def edit_doctor_profile(request):
    Doctor = apps.get_model('myapp', 'Doctor')
    doctor = Doctor.objects.get(user=request.user)

    if request.method == 'POST':
        form = DoctorProfileForm(request.POST, request.FILES, instance=doctor)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect('doctor_dashboard')
    else:
        form = DoctorProfileForm(instance=doctor)

    return render(request, 'edit_doctor_profile.html', {'form': form})


@login_required
def manage_doctors(request):
    if request.user.user_type != 'Admin':
        return redirect('login')

    Doctor = apps.get_model('myapp', 'Doctor')
    search_query = request.GET.get('search', '')
    
    if search_query:
        doctors = Doctor.objects.filter(name__icontains=search_query)
    else:
        doctors = Doctor.objects.all()

    return render(request, 'manage_doctors.html', {'doctors': doctors, 'search_query': search_query})

@login_required
def delete_doctor(request, id):
    Doctor = apps.get_model('myapp', 'Doctor')
    if request.user.user_type != 'Admin':
        return redirect('login')
    try:
        doctor = Doctor.objects.get(id=id)
        doctor.user.delete()  # delete Login object too
        doctor.delete()
        messages.success(request, "Doctor deleted successfully.")
    except Doctor.DoesNotExist:
        messages.error(request, "Doctor not found.")
    return redirect('manage_doctors')

@login_required
def edit_doctor(request, doctor_id):
    if request.user.user_type != 'Admin':
        return redirect('login')
    Doctor = apps.get_model('myapp', 'Doctor')
    doctor = get_object_or_404(Doctor, id=doctor_id)
    form = DoctorProfileForm(request.POST or None, request.FILES or None, instance=doctor)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, "Doctor updated.")
            return redirect('manage_doctors')

    return render(request, 'edit_doctor_admin.html', {'form': form, 'doctor': doctor})


@login_required
def manage_patients(request):
    Patient = apps.get_model('myapp', 'Patient')

    if request.user.user_type != 'Admin':
        return redirect('login')

    query = request.GET.get('q', '')
    patient_list = Patient.objects.all()

    if query:
        patient_list = patient_list.filter(Q(name__icontains=query))

    paginator = Paginator(patient_list, 5)
    page_number = request.GET.get('page')
    patients = paginator.get_page(page_number)

    return render(request, 'manage_patients.html', {'patients': patients, 'query': query})


@login_required
def delete_patient(request, id):
    Patient = apps.get_model('myapp', 'Patient')
    if request.user.user_type != 'Admin':
        return redirect('login')
    try:
        patient = Patient.objects.get(id=id)
        patient.user.delete()  # delete associated Login user
        patient.delete()
        messages.success(request, "Patient deleted successfully.")
    except Patient.DoesNotExist:
        messages.error(request, "Patient not found.")
    return redirect('manage_patients')



def set_doctor_availability(request):
    if request.method == 'POST':
        form = AvailabilityForm(request.POST)
        if form.is_valid():
            doctor = form.cleaned_data['doctor']
            date = form.cleaned_data['date']
            start = form.cleaned_data['start_hour']
            end = form.cleaned_data['end_hour']

            slots = []
            while datetime.combine(date, start) < datetime.combine(date, end):
                slot_end = (datetime.combine(date, start) + timedelta(minutes=30)).time()
                if datetime.combine(date, slot_end) > datetime.combine(date, end):
                    break
                availability = DoctorAvailability(
                    doctor=doctor, date=date,
                    start_time=start, end_time=slot_end
                )
                availability.save()
                start = slot_end
            return redirect('availability_success')
    else:
        form = AvailabilityForm()
    return render(request, 'admin/set_availability.html', {'form': form})


def set_availability(request):
    if not request.user.is_superuser:
        return redirect('home')

    if request.method == 'POST':
        form = AvailabilityForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('set_availability')
    else:
        form = AvailabilityForm()

    slots = Availability.objects.all().order_by('-date', 'start_time')
    return render(request, 'admin/set_availability.html', {'form': form, 'slots': slots})

@login_required
def search_doctors(request):
    query = request.GET.get('q', '')
    doctors = Doctor.objects.all()
    if query:
        doctors = doctors.filter(Q(name__icontains=query) | Q(specialization__icontains=query))
    return render(request, 'patients/search_doctors.html', {'doctors': doctors, 'query': query})

@login_required
def book_appointment_patient(request, doctor_id):
    doctor = Doctor.objects.get(id=doctor_id)
    available_slots = Availability.objects.filter(doctor=doctor).exclude(
        id__in=Appointment.objects.values_list('availability_id', flat=True)
    ).order_by('date', 'start_time')

    if request.method == 'POST':
        slot_id = request.POST.get('slot_id')
        reason = request.POST.get('reason', '')
        slot = Availability.objects.get(id=slot_id)

        # Prevent duplicate booking
        if Appointment.objects.filter(availability=slot).exists():
            return redirect('search_doctors')

        Appointment.objects.create(
            patient=request.user.patient,
            doctor=doctor,
            availability=slot,
            reason=reason
        )
        return redirect('patient_dashboard')

    return render(request, 'patients/book_appointment.html', {
        'doctor': doctor,
        'available_slots': available_slots
    })


@login_required
def doctor_appointments_view(request):
    doctor = request.user.doctor
    selected_date = request.GET.get('date')
    if selected_date:
        selected_date_obj = parse_date(selected_date)
    else:
        selected_date_obj = date.today()

    appointments = Appointment.objects.filter(
        doctor=doctor,
        date=selected_date_obj
    ).order_by('start_time')

    return render(request, 'doctor_appointments.html', {
        'appointments': appointments,
        'selected_date': selected_date_obj.isoformat()
    })



@login_required
def book_appointment_by_date(request, doctor_id):
    doctor = get_object_or_404(Doctor, id=doctor_id)
    selected_date = request.GET.get('date')
    time_slots = []
    booked_times = []

    if request.method == 'POST':
        selected_date = request.POST.get('date')
        slot_time = request.POST.get('slot')

        if not selected_date or not slot_time:
            messages.error(request, "Please select a date and time slot.")
        else:
            # Ensure the slot exists
            slot = TimeSlot.objects.filter(
                doctor=doctor, date=selected_date, time=slot_time
            ).first()

            if not slot:
                messages.error(request, "Invalid time slot selected.")
            elif Appointment.objects.filter(
                doctor=doctor, date=selected_date, time_slot=slot_time
            ).exists():
                messages.error(request, "This slot is already booked.")
            else:
                Appointment.objects.create(
                    doctor=doctor,
                    patient=request.user.patient,
                    date=selected_date,
                    time_slot=slot_time
                )
                messages.success(request, "Appointment booked successfully!")
                return redirect('patient_dashboard')

    # For GET or after form POST failure
    if selected_date:
        time_slots = TimeSlot.objects.filter(
            doctor=doctor, date=selected_date
        ).order_by('time')
        booked_times = Appointment.objects.filter(
            doctor=doctor, date=selected_date
        ).values_list('time_slot', flat=True)

    return render(request, 'patients/book_appointment.html', {
        'doctor': doctor,
        'selected_date': selected_date,
        'time_slots': time_slots,
        'booked_times': booked_times,
    })



@login_required
def doctor_appointments(request):
    if request.user.user_type != 'doctor':
        return redirect('login')

    doctor = Doctor.objects.get(user=request.user)
    selected_date = request.GET.get('date', date.today())

    appointments = Appointment.objects.filter(
        doctor=doctor,
        availability__date=selected_date
    ).order_by('availability__start_time')

    return render(request, 'doctor/appointments.html', {
        'appointments': appointments,
        'selected_date': selected_date
    })


@login_required
def cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)

    # Only the patient who booked it can cancel
    if appointment.patient.user != request.user:
        return HttpResponseForbidden("You are not allowed to cancel this appointment.")

    if request.method == "POST":
        appointment.delete()
        messages.success(request, "Appointment cancelled.")
        return redirect('patient_dashboard')  # or a dedicated appointment history page

    return render(request, 'patients/confirm_cancel.html', {
        'appointment': appointment
    })



@login_required
def patient_appointments(request):
    appointments = Appointment.objects.filter(
        patient=request.user.patient
    ).order_by('-availability__date')
    return render(request, 'patients/appointment_history.html', {'appointments': appointments})



@staff_member_required
def manage_time_slots(request):
    message = None
    doctors = Doctor.objects.all()

    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        date_str = request.POST.get('date')
        start_time_str = request.POST.get('start_time')
        end_time_str = request.POST.get('end_time')

        if doctor_id and date_str and start_time_str and end_time_str:
            doctor = Doctor.objects.get(id=doctor_id)
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
            start_time = datetime.strptime(start_time_str, "%H:%M").time()
            end_time = datetime.strptime(end_time_str, "%H:%M").time()

            current_dt = datetime.combine(date, start_time)
            end_dt = datetime.combine(date, end_time)

            count = 0
            while current_dt + timedelta(minutes=30) <= end_dt:
                slot_start = current_dt.time()
                slot_end = (current_dt + timedelta(minutes=30)).time()

                Availability.objects.get_or_create(
                    doctor=doctor,
                    date=date,
                    start_time=slot_start,
                    end_time=slot_end
                )

                current_dt += timedelta(minutes=30)
                count += 1

            message = f"{count} time slots added for Dr. {doctor.name} on {date}."

    return render(request, 'admin/set_availability.html', {
        'doctors': doctors,
        'message': message
    })
