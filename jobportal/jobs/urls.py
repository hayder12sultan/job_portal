from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/register/', views.register, name='register'),
    path('accounts/login/', views.user_login, name='login'),
    path('accounts/logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('jobs/', views.job_list, name='job_list'),
    path('jobs/<int:job_id>/', views.job_detail, name='job_detail'),
    path('jobs/<int:job_id>/apply/', views.apply_job, name='apply_job'),
    path('jobs/post/', views.post_job, name='post_job'),
    path('profile/seeker/', views.seeker_profile, name='seeker_profile'),
    path('profile/employer/', views.employer_profile, name='employer_profile'),
    path('applications/', views.employer_applications, name='employer_applications'),
    path('my-applications/', views.my_applications, name='my_applications'),
    path('schedule-interview/<int:application_id>/', views.schedule_interview, name='schedule_interview'),
    path('create-job-alert/', views.create_job_alert, name='create_job_alert'),
    path('take-test/<int:test_id>/', views.take_test, name='take_test'),
    path('update-application-status/<int:application_id>/', views.update_application_status, name='update_application_status'),
]