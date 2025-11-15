from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Producto
from .form import ProductoForm
from .forms_auth import RegistroForm, LoginForm


# Función para verificar si el usuario es administrador
def es_administrador(user):
    return user.is_staff or user.is_superuser


# Decorador personalizado para verificar si es admin con mensaje
def admin_requerido(function):
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Debes iniciar sesión para acceder a esta función.')
            return redirect('inventario:login')
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, '❌ Acceso denegado. Solo los administradores pueden realizar esta acción.')
            return redirect('inventario:catalogo_productos')
        return function(request, *args, **kwargs)
    return wrap


def landing(request):
    """Vista de la página de inicio/landing"""
    context = {}
    
    if request.user.is_authenticated:
        productos = Producto.objects.all()
        context['total_productos'] = productos.count()
        context['productos_disponibles'] = productos.filter(cantidad_en_stock__gt=10).count()
        context['productos_bajos'] = productos.filter(cantidad_en_stock__lte=10, cantidad_en_stock__gt=5).count()
        context['productos_criticos'] = productos.filter(cantidad_en_stock__lte=5).count()
    
    return render(request, 'landing.html', context)


def inicio(request):
    """Vista de inventario completo - Solo para administradores"""
    if not request.user.is_authenticated:
        return redirect('inventario:landing')
    
    if not (request.user.is_staff or request.user.is_superuser):
        # Redirigir clientes a la vista de catálogo
        return redirect('inventario:catalogo_productos')
    
    productos = Producto.objects.all()
    return render(request, 'inventario/index.html', {'productos': productos})


def catalogo_productos(request):
    """Vista de catálogo - Para clientes (solo lectura)"""
    productos = Producto.objects.all()
    total_productos = productos.count()
    
    context = {
        'productos': productos,
        'total_productos': total_productos,
    }
    return render(request, 'inventario/catalogo.html', context)


@admin_requerido
def agregar_producto(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES)
        if form.is_valid():
            producto = form.save()
            messages.success(request, f'¡Producto "{producto.nombre}" agregado exitosamente!')
            return redirect('inventario:index')
    else:
        form = ProductoForm()
    return render(request, 'inventario/agregar_producto.html', {'form': form})


@admin_requerido
def modificar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, f'¡Producto "{producto.nombre}" actualizado exitosamente!')
            return redirect('inventario:index')
    else:
        form = ProductoForm(instance=producto)
    return render(request, 'inventario/modificar_producto.html', {'form': form, 'producto': producto})


@admin_requerido
def eliminar_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    if request.method == 'POST':
        nombre = producto.nombre
        producto.delete()
        messages.warning(request, f'Producto "{nombre}" eliminado correctamente.')
        return redirect('inventario:index')
    return render(request, 'inventario/eliminar_producto.html', {'producto': producto})

@admin_requerido
def actualizar_stock(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    if request.method == 'POST':
        nueva_cantidad = request.POST.get('cantidad')
        producto.cantidad_en_stock = nueva_cantidad
        producto.save()
        messages.info(request, f'Stock de "{producto.nombre}" actualizado a {nueva_cantidad} unidades.')
        return redirect('inventario:index')
    return render(request, 'inventario/actualizar_stock.html', {'producto': producto})


# Vistas de Autenticación
def registro_view(request):
    if request.user.is_authenticated:
        return redirect('inventario:landing')
    
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'¡Bienvenido {user.first_name}! Tu cuenta ha sido creada exitosamente.')
            return redirect('inventario:landing')
    else:
        form = RegistroForm()
    return render(request, 'autenticacion/registro.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('inventario:landing')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'¡Bienvenido de nuevo, {user.first_name}!')
                return redirect('inventario:landing')
    else:
        form = LoginForm()
    return render(request, 'autenticacion/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión exitosamente.')
    return redirect('inventario:landing')