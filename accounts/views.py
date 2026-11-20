from django.contrib.auth import login
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from .models import CustomUser
from django.contrib.auth.views import LoginView
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import UserEditForm
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import SignUpForm
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

class SignUpView(CreateView):
    model = CustomUser
    template_name = 'accounts/register.html'
    form_class = SignUpForm

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        next_url = self.request.GET.get('next')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={self.request.get_host()}):
            return redirect(next_url)
        return redirect('blogs:home')

class UserLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={self.request.get_host()}):
            return next_url
        return reverse_lazy('blogs:home')

class UserEditView(LoginRequiredMixin ,UpdateView):
    model = CustomUser
    form_class = UserEditForm
    template_name = 'accounts/edit.html'
    success_url = reverse_lazy('blogs:home')
    def get_object(self, queryset = None):
        return self.request.user


@login_required
@require_POST
def delete_profile_image(request):
    user = request.user
    if user.profile_image.name == 'profiles/default_profile.png':
        return JsonResponse({'response': 'default_image'})
    user.profile_image.delete(save=True)
    return JsonResponse({'response': 'success'})
