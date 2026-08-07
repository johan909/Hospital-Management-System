"""
URL configuration for project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from myapp import views
from django.conf import settings
from django.conf.urls.static import static
from myapp.views import manage_time_slots
from myapp.views import doctor_appointments
from myapp.views import cancel_appointment
from myapp.views import search_doctors



urlpatterns = [
    path('', views.home, name='home'),
    path('admin/', admin.site.urls),
    path('login/', views.login_view, name='login'),
    path('register/doctor/', views.register_doctor, name='register_doctor'),
    path('register/patient/', views.register_patient, name='register_patient'),
    path('ad/', views.ad, name='ad'),
    path('logout/', views.logout_view, name='logout'),
    path('admin/manage-users/', views.manage_users, name='manage_users'),
    path('upload-report/', views.upload_report, name='upload_report'),
    path('view-reports/', views.view_reports, name='view_reports'),    
    path('edit-profile/', views.edit_profile, name='edit_profile'),
    path('edit-doctor-profile/', views.edit_doctor_profile, name='edit_doctor_profile'),
    path('delete-doctor/<int:id>/', views.delete_doctor, name='delete_doctor'),
    path('delete-patient/<int:id>/', views.delete_patient, name='delete_patient'),
    #path('admin/set-availability/', views.set_doctor_availability, name='set_doctor_availability'),
    #path('admin/set-availability/', views.set_availability, name='set_availability'),
    path('admin-dashboard/set-availability/', views.manage_time_slots, name='manage_time_slots'),

    path('doctor/appointments/', doctor_appointments, name='doctor_appointments'),
    path('search-doctors/', search_doctors, name='search_doctors'),
    path('appointments/cancel/<int:appointment_id>/', cancel_appointment, name='cancel_appointment'),
    path('book-by-date/', views.book_appointment_by_date, name='book_by_date'),
    path('book-appointment/<int:doctor_id>/', views.book_appointment_patient, name='book_appointment_patient'),





    path('manage-doctors/', views.manage_doctors, name='manage_doctors'),
    path('manage-patients/', views.manage_patients, name='manage_patients'),
    path('view-reports/', views.view_reports, name='view_reports'),      
   

    # Dashboard pages
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('doctor-dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('patient-dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('ai-analyze-report/', views.ai_analyze_report, name='ai_analyze_report'),
]

# For media/static
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)