from django.urls import path
from . import views

app_name = 'cafe'

urlpatterns = [
    # Public
    path('', views.HomeView.as_view(), name='home'),
    path('menu/<int:pk>/', views.MenuDetailView.as_view(), name='menu_detail'),
    path('cart/', views.CartView.as_view(), name='cart'),
    path('cart/add/<int:pk>/', views.AddToCartView.as_view(), name='add_to_cart'),
    path('cart/update/<int:pk>/', views.UpdateCartView.as_view(), name='update_cart'),
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('order/success/<int:pk>/', views.OrderSuccessView.as_view(), name='order_success'),
    path('receipt/pdf/<int:pk>/', views.DownloadReceiptPDFView.as_view(), name='receipt_pdf'),
    path('receipt/thermal/<int:pk>/', views.ThermalReceiptView.as_view(), name='receipt_thermal'),

    # Auth
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),

    # Dashboard
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    # Menu management (staff)
    path('dashboard/menu/', views.MenuListView.as_view(), name='menu_list'),
    path('dashboard/menu/create/', views.MenuCreateView.as_view(), name='menu_create'),
    path('dashboard/menu/<int:pk>/edit/', views.MenuEditView.as_view(), name='menu_edit'),
    path('dashboard/menu/<int:pk>/delete/', views.MenuDeleteView.as_view(), name='menu_delete'),

    # Table management (staff)
    path('dashboard/table/', views.TableListView.as_view(), name='table_list'),
    path('dashboard/table/create/', views.TableCreateView.as_view(), name='table_create'),
    path('dashboard/table/<int:pk>/delete/', views.TableDeleteView.as_view(), name='table_delete'),

    # Table monitoring
    path('dashboard/monitor/', views.TableMonitorView.as_view(), name='table_monitor'),
    path('dashboard/monitor/<int:pk>/', views.TableDetailView.as_view(), name='table_detail'),

    # Order management (staff)
    path('dashboard/orders/', views.OrderListView.as_view(), name='order_list'),
    path('dashboard/orders/<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('dashboard/orders/<int:pk>/complete/', views.OrderCompleteView.as_view(), name='order_complete'),
    path('dashboard/orders/<int:pk>/cancel/', views.OrderCancelView.as_view(), name='order_cancel'),

    # Owner: Karyawan
    path('dashboard/karyawan/', views.KaryawanListView.as_view(), name='karyawan_list'),
    path('dashboard/karyawan/create/', views.KaryawanCreateView.as_view(), name='karyawan_create'),
    path('dashboard/karyawan/<int:pk>/delete/', views.KaryawanDeleteView.as_view(), name='karyawan_delete'),
    path('dashboard/karyawan/<int:pk>/toggle-role/', views.KaryawanToggleRoleView.as_view(), name='karyawan_toggle_role'),

    # Owner: Generate Superuser
    path('generate-superuser/', views.GenerateSuperuserView.as_view(), name='generate_superuser'),
]
