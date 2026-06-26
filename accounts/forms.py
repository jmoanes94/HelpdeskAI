"""Account registration and profile forms."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from accounts.models import User


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
  """Login form that accepts username or email in the username field."""

  username = forms.CharField(
    label='Username or email',
    widget=forms.TextInput(attrs={
      'autofocus': True,
      'placeholder': 'Username or email address',
    }),
  )
  password = forms.CharField(
    label='Password',
    strip=False,
    widget=forms.PasswordInput(attrs={'placeholder': 'Password'}),
  )


class RegistrationForm(UserCreationForm):
  """User registration with email and role default."""

  email = forms.EmailField(required=True)

  class Meta:
    model = User
    fields = ['username', 'email', 'password1', 'password2']

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    for field in self.fields.values():
      field.widget.attrs.setdefault('class', 'form-control')

  def save(self, commit=True):
    user = super().save(commit=False)
    user.email = self.cleaned_data['email']
    user.role = User.Role.EMPLOYEE
    if commit:
      user.save()
    return user


class ProfileForm(forms.ModelForm):
  """Edit user profile fields."""

  class Meta:
    model = User
    fields = ['first_name', 'last_name', 'email', 'bio', 'department', 'profile_image', 'theme_preference']
