from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Profile
import re


class UserRegistrationForm(UserCreationForm):
    """Custom user registration form with additional fields"""
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your name',
        }),
        label='Name'
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email',
        }),
        label='Email'
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Choose a username',
        }),
        label='Username'
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Create a password',
        }),
        label='Password'
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirm your password',
        }),
        label='Confirm Password'
    )

    class Meta:
        model = User
        fields = ['first_name', 'username', 'email', 'password1', 'password2']

    def clean_email(self):
        """Validate that email is unique"""
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email

    def clean_username(self):
        """Validate that username is unique"""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username


class UserLoginForm(AuthenticationForm):
    """Custom login form that accepts username or email"""
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Username or Email',
        }),
        label='Username or Email'
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password',
        }),
        label='Password'
    )



class ProfileEditForm(forms.ModelForm):
    """Form for editing user profile"""
    first_name = forms.CharField(max_length=30, required=True, label='Name')

    class Meta:
        model = Profile
        fields = [
            'profile_photo', 'bio', 'college', 'location', 'interests', 'phone',
            'public_profile', 'show_college', 'allow_messages',
        ]
        widgets = {
            'profile_photo': forms.FileInput(attrs={'accept': 'image/*'}),
            'bio': forms.Textarea(attrs={'rows': 3, 'maxlength': 120}),
            'interests': forms.TextInput(attrs={'placeholder': 'Football, design, hackathons'}),
            'phone': forms.TextInput(attrs={'placeholder': '+91 98765 43210'}),
        }
        labels = {'college': 'College', 'phone': 'Phone number'}

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['first_name'].initial = self.user.first_name

    def clean_phone(self):
        """Validate phone number format"""
        phone = self.cleaned_data.get('phone')
        if phone:
            phone_cleaned = re.sub(r'[^0-9+]', '', phone)
            if not re.match(r'^\+?[0-9]{10,15}$', phone_cleaned):
                raise forms.ValidationError('Please enter a valid phone number (10-15 digits).')
            return phone_cleaned
        return phone

    def clean_profile_photo(self):
        """Validate profile photo size and type"""
        photo = self.cleaned_data.get('profile_photo')
        if photo and 'profile_photo' in self.changed_data:
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Profile photo size cannot exceed 5MB.')
            if photo.name.rsplit('.', 1)[-1].lower() not in ('jpg', 'jpeg', 'png', 'webp', 'gif'):
                raise forms.ValidationError('Use a JPG, PNG, WEBP or GIF image.')
        return photo

    def save(self, commit=True):
        """Save profile and update user's first_name"""
        profile = super().save(commit=False)
        if self.user:
            self.user.first_name = self.cleaned_data.get('first_name')
        if commit:
            profile.save()
            if self.user:
                self.user.profile = profile  # keep the save signal from using a stale copy
                self.user.save()
        return profile
