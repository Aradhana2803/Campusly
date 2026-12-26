from django.shortcuts import render, redirect
from django.http import Http404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.conf import settings
from django.contrib.auth import views as auth_views
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils.http import url_has_allowed_host_and_scheme
from core.ratelimit import too_many
from inbox.models import notify
from posts.queries import live_posts, mark_saved
from .forms import UserRegistrationForm, UserLoginForm, ProfileEditForm
from .models import Profile


def safe_next(request):
    """Only follow ?next= when it stays on this site."""
    url = request.POST.get('next') or request.GET.get('next')
    if url and url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()):
        return url
    return 'core:home'


class RegisterView(View):
    """User registration view"""
    template_name = 'accounts/register.html'
    form_class = UserRegistrationForm

    def get(self, request):
        # Redirect if already logged in
        if request.user.is_authenticated:
            return redirect('core:home')
        
        form = self.form_class()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = self.form_class(request.POST)
        if too_many(request, 'register', 10, 3600):
            messages.error(request, 'Too many sign-up attempts. Please try again later.')
            return render(request, self.template_name, {'form': self.form_class()}, status=429)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to Campusly, {user.first_name}! Your account has been created successfully.')
            # Delivery is best effort; the page never claims the mail was sent.
            if settings.EMAIL_ENABLED:
                send_mail(
                    'Welcome to Campusly',
                    render_to_string('registration/welcome_email.txt', {'user': user}),
                    None, [user.email], fail_silently=True,
                )
            return redirect(safe_next(request))
        return render(request, self.template_name, {'form': form})


class LoginView(View):
    """User login view that accepts username or email"""
    template_name = 'accounts/login.html'
    form_class = UserLoginForm

    def get(self, request):
        # Redirect if already logged in
        if request.user.is_authenticated:
            return redirect('core:home')
        
        form = self.form_class()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        if too_many(request, 'login', 10, 300):
            messages.error(request, 'Too many login attempts. Wait a few minutes and try again.')
            return render(request, self.template_name, {'form': self.form_class()}, status=429)
        
        # Get username/email from form
        username_or_email = request.POST.get('username')
        password = request.POST.get('password')
        
        # Try to authenticate with username first
        user = authenticate(request, username=username_or_email, password=password)
        
        # If authentication fails, try with email
        if user is None:
            # filter().first() avoids a crash if two old accounts share an email.
            user_obj = User.objects.filter(email__iexact=username_or_email or '').first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect(safe_next(request))
        else:
            messages.error(request, 'Invalid username/email or password. Please try again.')
            form = self.form_class()
            return render(request, self.template_name, {'form': form})


class LogoutView(LoginRequiredMixin, View):
    """User logout view"""
    login_url = 'accounts:login'

    def post(self, request):
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('core:home')


class ProfileView(LoginRequiredMixin, View):
    """User profile view"""
    template_name = 'accounts/profile.html'
    login_url = 'accounts:login'

    def get(self, request):
        profile, created = Profile.objects.get_or_create(user=request.user)
        active_posts_count = profile.get_active_posts_count()
        recent_posts = request.user.posts.filter(is_active=True).order_by('-created_at')[:6]
        return render(request, self.template_name, {
            'user': request.user,
            'profile': profile,
            'active_posts_count': active_posts_count,
            'total_posts_count': request.user.posts.count(),
            'recent_posts': recent_posts,
            'completion': profile.completion(),
        })


class EditProfileView(LoginRequiredMixin, View):
    """Edit profile view"""
    template_name = 'accounts/edit_profile.html'
    login_url = 'accounts:login'
    form_class = ProfileEditForm

    def get(self, request):
        profile, created = Profile.objects.get_or_create(user=request.user)
        form = self.form_class(instance=profile, user=request.user)
        return render(request, self.template_name, {
            'form': form,
            'profile': profile
        })

    def post(self, request):
        profile, created = Profile.objects.get_or_create(user=request.user)
        form = self.form_class(
            request.POST, 
            request.FILES, 
            instance=profile, 
            user=request.user
        )
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('accounts:profile')
        
        return render(request, self.template_name, {
            'form': form,
            'profile': profile
        })


def public_profile(request, username):
    member = get_object_or_404(User.objects.select_related('profile'), username=username, is_active=True)
    profile = getattr(member, 'profile', None)
    if profile is None or (not profile.public_profile and member != request.user):
        raise Http404('Profile not available')
    return render(request, 'accounts/public_profile.html', {
        'member': member,
        'profile': profile,
        'posts': mark_saved(live_posts().filter(user=member)[:30], request.user),
    })


class PasswordChange(auth_views.PasswordChangeView):
    template_name = 'registration/password_change.html'
    success_url = reverse_lazy('accounts:profile')

    def form_valid(self, form):
        response = super().form_valid(form)
        notify(self.request.user, 'ACCOUNT', 'Your password was changed.')
        messages.success(self.request, 'Your password has been changed.')
        return response


class PasswordReset(auth_views.PasswordResetView):
    template_name = 'registration/password_reset.html'
    email_template_name = 'registration/password_reset_email.txt'
    subject_template_name = 'registration/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')
    extra_context = {}

    def get_context_data(self, **kwargs):
        return super().get_context_data(email_enabled=settings.EMAIL_ENABLED, **kwargs)

    def post(self, request, *args, **kwargs):
        if not settings.EMAIL_ENABLED:
            return self.get(request, *args, **kwargs)
        if too_many(request, 'reset', 5, 3600):
            messages.error(request, 'Too many reset requests. Try again later.')
            return redirect('accounts:password_reset')
        return super().post(request, *args, **kwargs)
