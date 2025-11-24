from django.contrib import admin
from .models import Producto, PerfilUsuario, Compra, ItemCompra


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'tipo', 'precio', 'cantidad_en_stock']
    list_filter = ['tipo']
    search_fields = ['nombre', 'descripcion']


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ['user', 'fecha_nacimiento', 'telefono']
    search_fields = ['user__username', 'user__email']


class ItemCompraInline(admin.TabularInline):
    model = ItemCompra
    extra = 0
    readonly_fields = ['producto', 'cantidad', 'precio_unitario', 'subtotal']


@admin.register(Compra)
class CompraAdmin(admin.ModelAdmin):
    list_display = ['id', 'cliente', 'fecha_compra', 'total', 'descuento_cumpleaños', 'estado']
    list_filter = ['estado', 'descuento_cumpleaños', 'fecha_compra']
    search_fields = ['cliente__username', 'cliente__email']
    readonly_fields = ['fecha_compra', 'subtotal', 'total']
    inlines = [ItemCompraInline]

