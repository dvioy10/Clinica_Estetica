from django.contrib import admin
from .models import Cliente, ProductoConsumido, Servicio, CatalogoServicio

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'apellido', 'telefono', 'email', 'activo', 'fecha_registro')
    list_filter = ('activo', 'fecha_registro', 'fecha_nacimiento')
    search_fields = ('nombre', 'apellido', 'email', 'telefono')
    list_editable = ('activo',)
    date_hierarchy = 'fecha_registro'
    ordering = ('-fecha_registro',)


@admin.register(CatalogoServicio)
class CatalogoServicioAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'categoria', 'precio', 'duracion_estimada', 'activo')
    list_filter = ('categoria', 'activo', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')
    list_editable = ('activo', 'precio')
    ordering = ('categoria', 'nombre')


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'tipo_servicio', 'estilista', 'fecha_servicio', 'completado', 'total')
    list_filter = ('tipo_servicio', 'completado', 'fecha_servicio')
    search_fields = ('cliente__username', 'estilista__username', 'descripcion')
    date_hierarchy = 'fecha_servicio'
    ordering = ('-fecha_servicio',)
    readonly_fields = ('fecha_servicio',)


@admin.register(ProductoConsumido)
class ProductoConsumidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'producto', 'cantidad', 'total', 'servicio', 'fecha_consumo', 'registrado_por')
    list_filter = ('fecha_consumo', 'producto', 'servicio')
    search_fields = ('cliente__username', 'producto__nombre')
    date_hierarchy = 'fecha_consumo'
    ordering = ('-fecha_consumo',)
    readonly_fields = ('fecha_consumo',)
