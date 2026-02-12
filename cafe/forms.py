from django import forms
from django.contrib.auth.models import User
from .models import Menu, Category, Table


tw = 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-800 focus:border-transparent'


class LoginForm(forms.Form):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': tw, 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': tw, 'placeholder': 'Password'}))


class MenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = ['nama', 'deskripsi', 'harga', 'kategori', 'gambar', 'tersedia']
        widgets = {
            'nama': forms.TextInput(attrs={'class': tw}),
            'deskripsi': forms.Textarea(attrs={'class': tw, 'rows': 3}),
            'harga': forms.NumberInput(attrs={'class': tw}),
            'kategori': forms.Select(attrs={'class': tw}),
            'gambar': forms.ClearableFileInput(attrs={'class': tw}),
            'tersedia': forms.CheckboxInput(attrs={'class': 'w-5 h-5 text-amber-800'}),
        }


class TableForm(forms.ModelForm):
    class Meta:
        model = Table
        fields = ['nomor_meja']
        widgets = {
            'nomor_meja': forms.NumberInput(attrs={'class': tw}),
        }


class KaryawanForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': tw, 'placeholder': 'Password'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        widgets = {
            'username': forms.TextInput(attrs={'class': tw}),
            'email': forms.EmailInput(attrs={'class': tw}),
            'first_name': forms.TextInput(attrs={'class': tw}),
            'last_name': forms.TextInput(attrs={'class': tw}),
        }


class GenerateSuperuserForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': tw, 'placeholder': 'Email user'}))
