from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            messages.error(request, 'Akses ditolak. Hanya untuk staff.')
            return redirect('cafe:home')
        return view_func(request, *args, **kwargs)
    return wrapper


def superuser_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_superuser:
            messages.error(request, 'Akses ditolak. Hanya untuk owner.')
            return redirect('cafe:home')
        return view_func(request, *args, **kwargs)
    return wrapper
