from django.urls import path
from . import views

app_name = 'inventario'

urlpatterns = [
    path('', views.landing, name='landing'),
    path('inventario/', views.inicio, name='index'),
    path('catalogo/', views.catalogo_productos, name='catalogo_productos'),
    path('agregar/', views.agregar_producto, name='agregar_producto'),
    path('modificar/<int:producto_id>/', views.modificar_producto, name='modificar_producto'),
    path('eliminar/<int:producto_id>/', views.eliminar_producto, name='eliminar_producto'),
    path('actualizar-stock/<int:producto_id>/', views.actualizar_stock, name='actualizar_stock'),
    
    # URLs de autenticación
    path('registro/', views.registro_view, name='registro'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
