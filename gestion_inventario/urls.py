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
    
    # URLs de compra
    path('carrito/', views.carrito_compra, name='carrito_compra'),
    path('agregar-carrito/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),
    path('eliminar-carrito/<int:producto_id>/', views.eliminar_del_carrito, name='eliminar_del_carrito'),
    path('confirmar-compra/', views.confirmar_compra, name='confirmar_compra'),
    path('detalle-compra/<int:compra_id>/', views.detalle_compra, name='detalle_compra'),
    path('mis-compras/', views.mis_compras, name='mis_compras'),
    
    # URLs de gestión de usuarios (Solo Admin)
    path('usuarios/', views.listar_usuarios, name='listar_usuarios'),
    path('usuarios/editar/<int:user_id>/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/colaborador/<int:user_id>/', views.gestionar_colaborador, name='gestionar_colaborador'),
    path('usuarios/asignar-rol/<int:user_id>/', views.asignar_rol_rapido, name='asignar_rol_rapido'),
]
