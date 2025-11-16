from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User

class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label='名字 (First Name)')
    last_name = forms.CharField(max_length=30, required=True, label='姓氏 (Last Name)')
    email = forms.EmailField(required=True, label='邮箱 (Email)')
    age = forms.IntegerField(min_value=3, max_value=12, required=True, label='小朋友年齡 (Age)')
    
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'age', 'password1', 'password2')
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.age = self.cleaned_data['age']
        if commit:
            user.save()
        return user

class UserProfileForm(UserChangeForm):
    age = forms.IntegerField(min_value=3, max_value=12, required=True, label='小朋友年齡 (Age)')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'age')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make username, email, first_name, last_name, age editable
        self.fields['username'].disabled = False
        self.fields['email'].disabled = False
        self.fields['first_name'].disabled = False
        self.fields['last_name'].disabled = False
        self.fields['age'].disabled = False
