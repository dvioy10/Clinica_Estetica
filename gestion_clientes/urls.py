from django.urls import path
from . import views

app_name = 'clientes'

urlpatterns = [
    # URLs para Administradores
    path('', views.lista_clientes, name='lista_clientes'),
    path('modificar/<int:cliente_id>/', views.modificar_cliente, name='modificar_cliente'),
    path('eliminar/<int:cliente_id>/', views.eliminar_cliente, name='eliminar_cliente'),
    path('detalle/<int:cliente_id>/', views.detalle_cliente, name='detalle_cliente'),
    
    # Funcionalidades de productos para Admin
    path('productos/', views.lista_productos_catalogo, name='lista_productos'),
    path('registrar-consumo/', views.registrar_producto_consumido, name='registrar_consumo'),
    path('historial-consumos/', views.historial_consumos, name='historial_consumos'),
    path('buscar/', views.buscar_cliente, name='buscar_cliente'),
    
    # URLs para Estilistas
    path('estilista/productos-bajo-minimo/', views.productos_bajo_minimo, name='productos_bajo_minimo'),
    path('estilista/buscar-cliente/', views.buscar_cliente_servicio, name='buscar_cliente_servicio'),
    path('estilista/iniciar-servicio/<int:cliente_id>/', views.iniciar_servicio, name='iniciar_servicio'),
    path('estilista/registrar-productos/<int:servicio_id>/', views.registrar_productos_servicio, name='registrar_productos_servicio'),
    path('estilista/finalizar-servicio/<int:servicio_id>/', views.finalizar_servicio, name='finalizar_servicio'),
    path('estilista/mis-servicios/', views.mis_servicios, name='mis_servicios'),
    
    # URLs para Clientes
    path('cliente/mis-servicios/', views.mis_servicios_cliente, name='mis_servicios_cliente'),
    path('cliente/catalogo-servicios/', views.catalogo_servicios, name='catalogo_servicios'),
]
