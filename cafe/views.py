import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count
from django.utils.decorators import method_decorator

from .models import Category, Menu, Table, Order, OrderItem
from .forms import LoginForm, MenuForm, TableForm, KaryawanForm, GenerateSuperuserForm
from .decorators import staff_required, superuser_required
from .utils import generate_thermal_text, generate_pdf_receipt


# ============================================================
# PUBLIC VIEWS (Pelanggan - Tanpa Login)
# ============================================================

class HomeView(View):
    def get(self, request):
        kategori = request.GET.get('kategori')
        categories = Category.objects.all()
        menus = Menu.objects.filter(tersedia=True).select_related('kategori')
        if kategori:
            menus = menus.filter(kategori__nama=kategori)

        cart = request.session.get('cart', {})
        cart_count = sum(cart.values())

        return render(request, 'cafe/home.html', {
            'menus': menus,
            'categories': categories,
            'selected_kategori': kategori,
            'cart_count': cart_count,
        })


class MenuDetailView(View):
    def get(self, request, pk):
        menu = get_object_or_404(Menu, pk=pk, tersedia=True)
        return render(request, 'cafe/menu_detail.html', {'menu': menu})


class AddToCartView(View):
    def post(self, request, pk):
        menu = get_object_or_404(Menu, pk=pk, tersedia=True)
        cart = request.session.get('cart', {})
        key = str(pk)
        cart[key] = cart.get(key, 0) + 1
        request.session['cart'] = cart
        messages.success(request, f'{menu.nama} ditambahkan ke keranjang!')
        return redirect(request.META.get('HTTP_REFERER', 'cafe:home'))


class CartView(View):
    def get(self, request):
        cart = request.session.get('cart', {})
        items = []
        total = 0
        for menu_id, qty in cart.items():
            try:
                menu = Menu.objects.get(pk=int(menu_id))
                subtotal = menu.harga * qty
                total += subtotal
                items.append({'menu': menu, 'qty': qty, 'subtotal': subtotal})
            except Menu.DoesNotExist:
                continue

        return render(request, 'cafe/cart.html', {'items': items, 'total': total})


class UpdateCartView(View):
    def post(self, request, pk):
        cart = request.session.get('cart', {})
        key = str(pk)
        action = request.POST.get('action')

        if action == 'increase':
            cart[key] = cart.get(key, 0) + 1
        elif action == 'decrease':
            if cart.get(key, 0) > 1:
                cart[key] -= 1
            else:
                cart.pop(key, None)
        elif action == 'remove':
            cart.pop(key, None)

        request.session['cart'] = cart
        return redirect('cafe:cart')


class CheckoutView(View):
    def get(self, request):
        cart = request.session.get('cart', {})
        if not cart:
            messages.warning(request, 'Keranjang kosong!')
            return redirect('cafe:home')

        items = []
        total = 0
        for menu_id, qty in cart.items():
            try:
                menu = Menu.objects.get(pk=int(menu_id))
                subtotal = menu.harga * qty
                total += subtotal
                items.append({'menu': menu, 'qty': qty, 'subtotal': subtotal})
            except Menu.DoesNotExist:
                continue

        tables = Table.objects.filter(status=True)
        return render(request, 'cafe/checkout.html', {
            'items': items,
            'total': total,
            'tables': tables,
        })

    def post(self, request):
        cart = request.session.get('cart', {})
        if not cart:
            messages.warning(request, 'Keranjang kosong!')
            return redirect('cafe:home')

        table_id = request.POST.get('table_id')
        if not table_id:
            messages.error(request, 'Pilih nomor meja!')
            return redirect('cafe:checkout')

        table = get_object_or_404(Table, pk=table_id, status=True)

        order = Order.objects.create(table=table)

        for menu_id, qty in cart.items():
            try:
                menu = Menu.objects.get(pk=int(menu_id))
                OrderItem.objects.create(order=order, menu=menu, jumlah=qty)
            except Menu.DoesNotExist:
                continue

        order.hitung_total()

        # Mark table as occupied
        table.status = False
        table.save()

        # Clear cart
        request.session['cart'] = {}

        return redirect('cafe:order_success', pk=order.pk)


class OrderSuccessView(View):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        return render(request, 'cafe/order_success.html', {'order': order})


class DownloadReceiptPDFView(View):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        buffer = generate_pdf_receipt(order)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="struk_order_{order.pk}.pdf"'
        return response


class ThermalReceiptView(View):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        width = int(request.GET.get('width', 32))
        text = generate_thermal_text(order, width=width)
        return HttpResponse(text, content_type='text/plain; charset=utf-8')


# ============================================================
# AUTH VIEWS
# ============================================================

class LoginView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('cafe:dashboard')
        return render(request, 'cafe/login.html', {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
            )
            if user and user.is_staff:
                login(request, user)
                return redirect('cafe:dashboard')
            else:
                messages.error(request, 'Username/password salah atau bukan staff.')
        return render(request, 'cafe/login.html', {'form': form})


class LogoutView(View):
    def get(self, request):
        logout(request)
        return redirect('cafe:home')


# ============================================================
# DASHBOARD (Staff & Owner)
# ============================================================

@method_decorator(staff_required, name='dispatch')
class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        today = timezone.localtime(timezone.now()).date()

        total_menu = Menu.objects.count()
        total_table = Table.objects.count()
        meja_terisi = Table.objects.filter(status=False).count()
        order_aktif = Order.objects.filter(status_order='aktif').count()

        pendapatan_hari_ini = Order.objects.filter(
            tanggal__date=today,
            status_order='selesai',
        ).aggregate(total=Sum('total_harga'))['total'] or 0

        menu_terlaris = (
            OrderItem.objects
            .values('menu__nama')
            .annotate(total_qty=Sum('jumlah'))
            .order_by('-total_qty')[:5]
        )

        recent_orders = Order.objects.select_related('table')[:10]

        return render(request, 'cafe/dashboard.html', {
            'total_menu': total_menu,
            'total_table': total_table,
            'meja_terisi': meja_terisi,
            'order_aktif': order_aktif,
            'pendapatan_hari_ini': pendapatan_hari_ini,
            'menu_terlaris': menu_terlaris,
            'recent_orders': recent_orders,
        })


# ============================================================
# MENU MANAGEMENT (Staff)
# ============================================================

@method_decorator(staff_required, name='dispatch')
class MenuListView(LoginRequiredMixin, View):
    def get(self, request):
        menus = Menu.objects.select_related('kategori').all()
        return render(request, 'cafe/staff/menu_list.html', {'menus': menus})


@method_decorator(staff_required, name='dispatch')
class MenuCreateView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'cafe/staff/menu_form.html', {'form': MenuForm(), 'title': 'Tambah Menu'})

    def post(self, request):
        form = MenuForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Menu berhasil ditambahkan!')
            return redirect('cafe:menu_list')
        return render(request, 'cafe/staff/menu_form.html', {'form': form, 'title': 'Tambah Menu'})


@method_decorator(staff_required, name='dispatch')
class MenuEditView(LoginRequiredMixin, View):
    def get(self, request, pk):
        menu = get_object_or_404(Menu, pk=pk)
        form = MenuForm(instance=menu)
        return render(request, 'cafe/staff/menu_form.html', {'form': form, 'title': 'Edit Menu', 'menu': menu})

    def post(self, request, pk):
        menu = get_object_or_404(Menu, pk=pk)
        form = MenuForm(request.POST, request.FILES, instance=menu)
        if form.is_valid():
            form.save()
            messages.success(request, 'Menu berhasil diupdate!')
            return redirect('cafe:menu_list')
        return render(request, 'cafe/staff/menu_form.html', {'form': form, 'title': 'Edit Menu', 'menu': menu})


@method_decorator(staff_required, name='dispatch')
class MenuDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        menu = get_object_or_404(Menu, pk=pk)
        menu.delete()
        messages.success(request, 'Menu berhasil dihapus!')
        return redirect('cafe:menu_list')


# ============================================================
# TABLE MANAGEMENT (Staff)
# ============================================================

@method_decorator(staff_required, name='dispatch')
class TableListView(LoginRequiredMixin, View):
    def get(self, request):
        tables = Table.objects.all()
        return render(request, 'cafe/staff/table_list.html', {'tables': tables})


@method_decorator(staff_required, name='dispatch')
class TableCreateView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'cafe/staff/table_form.html', {'form': TableForm(), 'title': 'Tambah Meja'})

    def post(self, request):
        form = TableForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Meja berhasil ditambahkan!')
            return redirect('cafe:table_list')
        return render(request, 'cafe/staff/table_form.html', {'form': form, 'title': 'Tambah Meja'})


@method_decorator(staff_required, name='dispatch')
class TableDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        table = get_object_or_404(Table, pk=pk)
        table.delete()
        messages.success(request, 'Meja berhasil dihapus!')
        return redirect('cafe:table_list')


# ============================================================
# TABLE MONITORING (Staff)
# ============================================================

@method_decorator(staff_required, name='dispatch')
class TableMonitorView(LoginRequiredMixin, View):
    def get(self, request):
        tables = Table.objects.all()
        return render(request, 'cafe/staff/table_monitor.html', {'tables': tables})


@method_decorator(staff_required, name='dispatch')
class TableDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        table = get_object_or_404(Table, pk=pk)
        active_order = Order.objects.filter(table=table, status_order='aktif').first()
        return render(request, 'cafe/staff/table_detail.html', {
            'table': table,
            'order': active_order,
        })


# ============================================================
# ORDER MANAGEMENT (Staff)
# ============================================================

@method_decorator(staff_required, name='dispatch')
class OrderListView(LoginRequiredMixin, View):
    def get(self, request):
        status = request.GET.get('status', 'aktif')
        orders = Order.objects.select_related('table').filter(status_order=status)
        return render(request, 'cafe/staff/order_list.html', {
            'orders': orders,
            'current_status': status,
        })


@method_decorator(staff_required, name='dispatch')
class OrderDetailView(LoginRequiredMixin, View):
    def get(self, request, pk):
        order = get_object_or_404(Order.objects.select_related('table'), pk=pk)
        items = order.items.select_related('menu').all()
        return render(request, 'cafe/staff/order_detail.html', {'order': order, 'items': items})


@method_decorator(staff_required, name='dispatch')
class OrderCompleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        order.status_order = 'selesai'
        order.save()

        # Free the table
        if order.table:
            order.table.status = True
            order.table.save()

        messages.success(request, f'Order #{order.pk} selesai!')
        return redirect('cafe:order_list')


@method_decorator(staff_required, name='dispatch')
class OrderCancelView(LoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        order.status_order = 'dibatalkan'
        order.save()

        if order.table:
            order.table.status = True
            order.table.save()

        messages.success(request, f'Order #{order.pk} dibatalkan!')
        return redirect('cafe:order_list')


# ============================================================
# OWNER: KARYAWAN MANAGEMENT
# ============================================================

@method_decorator(superuser_required, name='dispatch')
class KaryawanListView(LoginRequiredMixin, View):
    def get(self, request):
        karyawan = User.objects.filter(is_staff=True, is_superuser=False)
        return render(request, 'cafe/owner/karyawan_list.html', {'karyawan': karyawan})


@method_decorator(superuser_required, name='dispatch')
class KaryawanCreateView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'cafe/owner/karyawan_form.html', {'form': KaryawanForm(), 'title': 'Tambah Karyawan'})

    def post(self, request):
        form = KaryawanForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.is_staff = True
            user.save()
            messages.success(request, 'Karyawan berhasil ditambahkan!')
            return redirect('cafe:karyawan_list')
        return render(request, 'cafe/owner/karyawan_form.html', {'form': form, 'title': 'Tambah Karyawan'})


@method_decorator(superuser_required, name='dispatch')
class KaryawanDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk, is_staff=True, is_superuser=False)
        user.delete()
        messages.success(request, 'Karyawan berhasil dihapus!')
        return redirect('cafe:karyawan_list')


@method_decorator(superuser_required, name='dispatch')
class KaryawanToggleRoleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk, is_superuser=False)
        user.is_staff = not user.is_staff
        user.save()
        status = 'staff' if user.is_staff else 'non-staff'
        messages.success(request, f'{user.username} sekarang {status}.')
        return redirect('cafe:karyawan_list')


# ============================================================
# OWNER: GENERATE SUPERUSER
# ============================================================

@method_decorator(superuser_required, name='dispatch')
class GenerateSuperuserView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'cafe/owner/generate_superuser.html', {'form': GenerateSuperuserForm()})

    def post(self, request):
        form = GenerateSuperuserForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                user.is_staff = True
                user.is_superuser = True
                user.save()
                messages.success(request, f'{user.username} ({email}) sekarang menjadi superuser!')
            except User.DoesNotExist:
                messages.error(request, f'User dengan email {email} tidak ditemukan.')
        return render(request, 'cafe/owner/generate_superuser.html', {'form': form})
