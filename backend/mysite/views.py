from django.shortcuts import render, redirect

def home(request):
    return render(request, 'home.html')

def custom_403_handler(request, exception=None):
    return redirect('home')

def custom_404_handler(request, exception=None):
    return redirect('home')

