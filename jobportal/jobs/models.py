from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class SeekerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    location = models.CharField(max_length=200)
    skills = models.TextField(help_text="Enter skills separated by commas")
    experience = models.TextField()
    education = models.TextField()
    resume_file = models.FileField(upload_to='resumes/', null=True, blank=True)
    
    def __str__(self):
        return self.full_name

class EmployerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    company_name = models.CharField(max_length=200)
    company_description = models.TextField()
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    location = models.CharField(max_length=200)
    
    def __str__(self):
        return self.company_name

class Job(models.Model):
    JOB_TYPES = [
        ('Full-time', 'Full-time'),
        ('Part-time', 'Part-time'),
        ('Contract', 'Contract'),
    ]
    
    employer = models.ForeignKey(EmployerProfile, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    requirements = models.TextField()
    location = models.CharField(max_length=200)
    salary_min = models.DecimalField(max_digits=10, decimal_places=2)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2)
    job_type = models.CharField(max_length=20, choices=JOB_TYPES)
    posted_date = models.DateTimeField(auto_now_add=True)
    deadline = models.DateField()
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.title

class Application(models.Model):
    STATUS_CHOICES = [
        ('Applied', 'Applied'),
        ('Reviewed', 'Reviewed'),
        ('Shortlisted', 'Shortlisted'),
        ('Rejected', 'Rejected'),
    ]
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    seeker = models.ForeignKey(SeekerProfile, on_delete=models.CASCADE)
    cover_letter = models.TextField()
    applied_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Applied')
    
    class Meta:
        unique_together = ['job', 'seeker']
    
    def __str__(self):
        return f"{self.seeker.full_name} - {self.job.title}"

class Interview(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Completed', 'Completed'),
    ]
    
    application = models.OneToOneField(Application, on_delete=models.CASCADE)
    scheduled_date = models.DateTimeField()
    meeting_link = models.URLField()
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    
    def __str__(self):
        return f"Interview - {self.application.job.title} - {self.application.seeker.full_name}"

class JobAlert(models.Model):
    FREQUENCY_CHOICES = [
        ('Daily', 'Daily'),
        ('Weekly', 'Weekly'),
    ]
    
    seeker = models.ForeignKey(SeekerProfile, on_delete=models.CASCADE)
    keywords = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    job_type = models.CharField(max_length=20, choices=Job.JOB_TYPES)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES)
    created_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.seeker.full_name} - {self.keywords}"

class Test(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    created_by = models.ForeignKey(EmployerProfile, on_delete=models.CASCADE)
    created_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class Question(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    question_text = models.CharField(max_length=500)
    option1 = models.CharField(max_length=200)
    option2 = models.CharField(max_length=200)
    option3 = models.CharField(max_length=200)
    option4 = models.CharField(max_length=200)
    correct_answer = models.IntegerField(choices=[(1, 'Option 1'), (2, 'Option 2'), (3, 'Option 3'), (4, 'Option 4')])
    
    def __str__(self):
        return self.question_text

class TestResult(models.Model):
    seeker = models.ForeignKey(SeekerProfile, on_delete=models.CASCADE)
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    score = models.IntegerField()
    completed_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.seeker.full_name} - {self.test.title} - {self.score}%"