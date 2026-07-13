from allauth.account.adapter import DefaultAccountAdapter

class NoSignupAccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request):
        """
        Disable signup for allauth.
        Only allows users created by admin.
        """
        return False

    def get_password_change_redirect_url(self, request):
        """
        Redirect to home page after successful password change.
        """
        return '/'

