from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db import IntegrityError
import json
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import datetime
from .models import *

def home(request):
    jobs = Job.objects.filter(is_active=True, deadline__gte=timezone.now().date())[:5]
    
    if request.method == 'POST':
        keyword = request.POST.get('keyword', '')
        location = request.POST.get('location', '')
        job_type = request.POST.get('job_type', '')
        
        jobs = Job.objects.filter(is_active=True, deadline__gte=timezone.now().date())
        
        if keyword:
            jobs = jobs.filter(title__icontains=keyword) | jobs.filter(description__icontains=keyword)
        if location:
            jobs = jobs.filter(location__icontains=location)
        if job_type:
            jobs = jobs.filter(job_type=job_type)
        
        return render(request, 'jobs/job_list.html', {'jobs': jobs, 'search_performed': True})
    
    return render(request, 'jobs/home.html', {'recent_jobs': jobs})

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        email = request.POST['email']
        user_type = request.POST['user_type']
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            return render(request, 'jobs/register.html', {
                'error': 'Username already exists. Please choose a different username.'
            })
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            return render(request, 'jobs/register.html', {
                'error': 'Email already registered. Please use a different email or login.'
            })
        
        # Check password strength (basic)
        if len(password) < 6:
            return render(request, 'jobs/register.html', {
                'error': 'Password must be at least 6 characters long.'
            })
        
        try:
            # Create user
            user = User.objects.create_user(username=username, password=password, email=email)
            
            # Create profile based on user type
            if user_type == 'seeker':
                # Validate required fields for seeker
                required_fields = ['full_name', 'phone', 'seeker_location', 'skills', 'experience', 'education']
                for field in required_fields:
                    if not request.POST.get(field):
                        user.delete()  # Delete the user if profile creation fails
                        return render(request, 'jobs/register.html', {
                            'error': f'{field.replace("_", " ").title()} is required.'
                        })
                
                SeekerProfile.objects.create(
                    user=user,
                    full_name=request.POST['full_name'],
                    email=email,
                    phone=request.POST['phone'],
                    location=request.POST['seeker_location'],  # Use seeker_location
                    skills=request.POST['skills'],
                    experience=request.POST['experience'],
                    education=request.POST['education']
                )
            else:  # employer
                # Validate required fields for employer
                required_fields = ['company_name', 'company_description', 'employer_location']
                for field in required_fields:
                    if not request.POST.get(field):
                        user.delete()  # Delete the user if profile creation fails
                        return render(request, 'jobs/register.html', {
                            'error': f'{field.replace("_", " ").title()} is required.'
                        })
                
                EmployerProfile.objects.create(
                    user=user,
                    company_name=request.POST['company_name'],
                    company_description=request.POST['company_description'],
                    website=request.POST.get('website', ''),
                    location=request.POST['employer_location']  # Use employer_location
                )
            
            # Automatically log in the user after registration
            login(request, user)
            return redirect('dashboard')
            
        except IntegrityError:
            return render(request, 'jobs/register.html', {
                'error': 'Registration failed. Please try again.'
            })
        except Exception as e:
            return render(request, 'jobs/register.html', {
                'error': f'An error occurred: {str(e)}'
            })
    
    return render(request, 'jobs/register.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            return render(request, 'jobs/login.html', {'error': 'Invalid credentials'})
    
    return render(request, 'jobs/login.html')

def user_logout(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard(request):
    try:
        seeker_profile = SeekerProfile.objects.get(user=request.user)
        applications = Application.objects.filter(seeker=seeker_profile)
        interviews = Interview.objects.filter(application__seeker=seeker_profile)
        job_alerts = JobAlert.objects.filter(seeker=seeker_profile)
        return render(request, 'jobs/dashboard.html', {
            'profile': seeker_profile,
            'applications': applications,
            'interviews': interviews,
            'job_alerts': job_alerts,
            'user_type': 'seeker'
        })
    except SeekerProfile.DoesNotExist:
        try:
            employer_profile = EmployerProfile.objects.get(user=request.user)
            jobs = Job.objects.filter(employer=employer_profile)
            applications = Application.objects.filter(job__employer=employer_profile)
            interviews = Interview.objects.filter(application__job__employer=employer_profile)
            return render(request, 'jobs/dashboard.html', {
                'profile': employer_profile,
                'jobs': jobs,
                'applications': applications,
                'interviews': interviews,
                'user_type': 'employer'
            })
        except EmployerProfile.DoesNotExist:
            return redirect('home')

@login_required
def seeker_profile(request):
    profile = get_object_or_404(SeekerProfile, user=request.user)
    
    if request.method == 'POST':
        profile.full_name = request.POST['full_name']
        profile.email = request.POST['email']
        profile.phone = request.POST['phone']
        profile.location = request.POST['location']
        profile.skills = request.POST['skills']
        profile.experience = request.POST['experience']
        profile.education = request.POST['education']
        
        if 'resume_file' in request.FILES:
            profile.resume_file = request.FILES['resume_file']
        
        profile.save()
        return redirect('dashboard')
    
    return render(request, 'jobs/seeker_profile.html', {'profile': profile})

@login_required
def employer_profile(request):
    profile = get_object_or_404(EmployerProfile, user=request.user)
    
    if request.method == 'POST':
        profile.company_name = request.POST['company_name']
        profile.company_description = request.POST['company_description']
        profile.website = request.POST['website']
        profile.location = request.POST['location']
        
        if 'logo' in request.FILES:
            profile.logo = request.FILES['logo']
        
        profile.save()
        return redirect('dashboard')
    
    return render(request, 'jobs/employer_profile.html', {'profile': profile})

def job_list(request):
    jobs = Job.objects.filter(is_active=True, deadline__gte=timezone.now().date())
    return render(request, 'jobs/job_list.html', {'jobs': jobs})

def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    has_applied = False
    tests = Test.objects.filter(created_by=job.employer)
    user_type = None
    
    if request.user.is_authenticated:
        # Determine if the logged-in user is a seeker or employer
        try:
            seeker = SeekerProfile.objects.get(user=request.user)
            has_applied = Application.objects.filter(job=job, seeker=seeker).exists()
            user_type = 'seeker'
        except SeekerProfile.DoesNotExist:
            try:
                EmployerProfile.objects.get(user=request.user)
                user_type = 'employer'
            except EmployerProfile.DoesNotExist:
                user_type = None
    
    return render(request, 'jobs/job_detail.html', {
        'job': job,
        'has_applied': has_applied,
        'tests': tests,
        'user_type': user_type,
    })

@login_required
def post_job(request):
    try:
        employer = EmployerProfile.objects.get(user=request.user)
    except EmployerProfile.DoesNotExist:
        return redirect('home')
    
    if request.method == 'POST':
        job = Job.objects.create(
            employer=employer,
            title=request.POST['title'],
            description=request.POST['description'],
            requirements=request.POST['requirements'],
            location=request.POST['location'],
            salary_min=request.POST['salary_min'],
            salary_max=request.POST['salary_max'],
            job_type=request.POST['job_type'],
            deadline=request.POST['deadline']
        )
        
        # Send email alerts
        alerts = JobAlert.objects.filter(
            keywords__icontains=job.title,
            location__icontains=job.location,
            job_type=job.job_type
        )
        
        for alert in alerts:
            send_mail(
                f'New Job Alert: {job.title}',
                f'A new job matching your criteria has been posted: {job.title} at {job.employer.company_name}',
                settings.EMAIL_HOST_USER,
                [alert.seeker.email],
                fail_silently=True,
            )
        
        return redirect('dashboard')
    
    return render(request, 'jobs/post_job.html')

@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    
    # Only job seekers are allowed to apply for jobs
    try:
        seeker = SeekerProfile.objects.get(user=request.user)
    except SeekerProfile.DoesNotExist:
        # If the user is not a seeker (likely an employer), redirect them back to the job detail page
        return redirect('job_detail', job_id=job_id)
    
    if request.method == 'POST':
        Application.objects.create(
            job=job,
            seeker=seeker,
            cover_letter=request.POST['cover_letter']
        )
        
        # Notify employer
        send_mail(
            f'New Application: {job.title}',
            f'{seeker.full_name} has applied for {job.title}. Check your dashboard for details.',
            settings.EMAIL_HOST_USER,
            [job.employer.user.email],
            fail_silently=True,
        )
        
        return redirect('job_detail', job_id=job_id)
    
    return render(request, 'jobs/apply_job.html', {'job': job})

@login_required
def employer_applications(request):
    employer = get_object_or_404(EmployerProfile, user=request.user)
    applications = Application.objects.filter(job__employer=employer)
    return render(request, 'jobs/applications.html', {'applications': applications})

@login_required
def my_applications(request):
    seeker = get_object_or_404(SeekerProfile, user=request.user)
    applications = Application.objects.filter(seeker=seeker)
    return render(request, 'jobs/my_applications.html', {'applications': applications})

@login_required
def schedule_interview(request, application_id):
    application = get_object_or_404(Application, id=application_id)
    
    if request.method == 'POST':
        interview = Interview.objects.create(
            application=application,
            scheduled_date=request.POST['scheduled_date'],
            meeting_link=request.POST['meeting_link'],
            notes=request.POST['notes']
        )
        
        # Notify seeker
        send_mail(
            f'Interview Scheduled: {application.job.title}',
            f'Your interview has been scheduled for {interview.scheduled_date}. Meeting link: {interview.meeting_link}',
            settings.EMAIL_HOST_USER,
            [application.seeker.email],
            fail_silently=True,
        )
        
        return redirect('dashboard')
    
    return render(request, 'jobs/schedule_interview.html', {'application': application})

@login_required
def create_job_alert(request):
    seeker = get_object_or_404(SeekerProfile, user=request.user)
    
    if request.method == 'POST':
        JobAlert.objects.create(
            seeker=seeker,
            keywords=request.POST['keywords'],
            location=request.POST['location'],
            job_type=request.POST['job_type'],
            frequency=request.POST['frequency']
        )
        return redirect('dashboard')
    
    return render(request, 'jobs/create_job_alert.html')

@login_required
def take_test(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    seeker = get_object_or_404(SeekerProfile, user=request.user)
    questions = Question.objects.filter(test=test)
    
    if request.method == 'POST':
        score = 0
        total_questions = questions.count()
        
        for question in questions:
            selected = request.POST.get(f'question_{question.id}')
            if selected and int(selected) == question.correct_answer:
                score += 1
        
        percentage = int((score / total_questions) * 100) if total_questions > 0 else 0
        
        TestResult.objects.create(
            seeker=seeker,
            test=test,
            score=percentage
        )
        
        return render(request, 'jobs/test_result.html', {'score': percentage, 'test': test})
    
    return render(request, 'jobs/take_test.html', {'test': test, 'questions': questions})

@login_required
def update_application_status(request, application_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            application = Application.objects.get(id=application_id)
            
            # Verify that the employer owns this application
            if application.job.employer.user != request.user:
                return JsonResponse({'error': 'Unauthorized'}, status=403)
            
            application.status = data['status']
            application.save()
            
            # Notify the seeker about status change
            send_mail(
                f'Application Status Updated: {application.job.title}',
                f'Your application status has been updated to: {application.status}',
                settings.EMAIL_HOST_USER,
                [application.seeker.email],
                fail_silently=True,
            )
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)
