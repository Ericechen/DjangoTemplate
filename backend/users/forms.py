from django import forms
from django.contrib.auth.forms import AdminUserCreationForm
from .models import CustomUser

class CustomUserCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = CustomUser
        fields = ('email', 'username', 'job_title', 'phone')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'usable_password' in self.fields:
            self.fields['usable_password'].widget = forms.HiddenInput()
        if 'email' in self.fields:
            self.fields['email'].required = True

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            qs = CustomUser.objects.filter(email=email)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("此電子信箱已被註冊。")
        return email


