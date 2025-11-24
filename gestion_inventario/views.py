from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User, Group
from django.db.models import Q
from .models import Producto, Compra, ItemCompra, PerfilColaborador
from .form import ProductoForm
from .forms_auth import RegistroForm, LoginForm
from .forms_usuarios import CambiarRolForm, PerfilColaboradorForm, EditarUsuarioBasicoForm
from decimal import Decimal
from datetime import date
from django.db import transaction


# Funciones auxiliares para verificar grupos
def es_administrador(user):
    """Verifica si el usuario es administrador"""
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def es_estilista(user):
    """Verifica si el usuario es estilista"""
    return user.groups.filter(name='Estilista').exists()


def es_cliente(user):
    """Verifica si el usuario es cliente"""
    return user.groups.filter(name='Cliente').exists()


def puede_comprar(user):
    """Verifica si el usuario puede realizar compras (solo clientes)"""
    if not user.is_authenticated:
        return False
    # Solo los clientes pueden comprar, no admins ni estilistas
    return es_cliente(user) and not user.is_staff and not user.is_superuser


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
    
    # Verificar si puede comprar usando el sistema de grupos
    user_puede_comprar = puede_comprar(request.user) if request.user.is_authenticated else False
    
    context = {
        'productos': productos,
        'total_productos': total_productos,
        'puede_comprar': user_puede_comprar,
        'es_estilista': es_estilista(request.user) if request.user.is_authenticated else False,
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


# Vistas de Compra
@login_required(login_url='inventario:login')
def carrito_compra(request):
    """Vista para mostrar el carrito de compra"""
    # Bloquear acceso a no-clientes
    if not puede_comprar(request.user):
        messages.error(request, '❌ Los administradores y estilistas no pueden realizar compras.')
        return redirect('inventario:catalogo_productos')
    
    carrito = request.session.get('carrito', {})
    items_carrito = []
    subtotal = Decimal('0.00')
    
    for producto_id, cantidad in carrito.items():
        try:
            producto = Producto.objects.get(id=producto_id)
            total_item = producto.precio * cantidad
            items_carrito.append({
                'producto': producto,
                'cantidad': cantidad,
                'total': total_item
            })
            subtotal += total_item
        except Producto.DoesNotExist:
            continue
    
    # Verificar si el cliente cumple años hoy (solo para clientes)
    tiene_descuento = False
    porcentaje_descuento = Decimal('0')
    if es_cliente(request.user) and hasattr(request.user, 'perfil') and request.user.perfil.tiene_cumpleaños_hoy():
        tiene_descuento = True
        porcentaje_descuento = Decimal('20')
    
    descuento = subtotal * (porcentaje_descuento / Decimal('100'))
    total = subtotal - descuento
    
    context = {
        'items_carrito': items_carrito,
        'subtotal': subtotal,
        'tiene_descuento': tiene_descuento,
        'porcentaje_descuento': porcentaje_descuento,
        'descuento': descuento,
        'total': total
    }
    
    return render(request, 'inventario/carrito_compra.html', context)


@login_required(login_url='inventario:login')
def agregar_al_carrito(request, producto_id):
    """Agregar producto al carrito de compra"""
    if not puede_comprar(request.user):
        messages.error(request, '❌ Los administradores y estilistas no pueden realizar compras.')
        return redirect('inventario:catalogo_productos')
    
    producto = get_object_or_404(Producto, id=producto_id)
    
    if request.method == 'POST':
        cantidad = int(request.POST.get('cantidad', 1))
        
        if cantidad > producto.cantidad_en_stock:
            messages.error(request, f'❌ Stock insuficiente. Solo hay {producto.cantidad_en_stock} unidades disponibles.')
            return redirect('inventario:catalogo_productos')
        
        # Obtener o crear carrito en sesión
        carrito = request.session.get('carrito', {})
        
        # Agregar o actualizar cantidad en carrito
        producto_id_str = str(producto_id)
        if producto_id_str in carrito:
            carrito[producto_id_str] += cantidad
        else:
            carrito[producto_id_str] = cantidad
        
        # Verificar que no exceda el stock
        if carrito[producto_id_str] > producto.cantidad_en_stock:
            carrito[producto_id_str] = producto.cantidad_en_stock
            messages.warning(request, f'⚠️ Se ajustó la cantidad al stock disponible ({producto.cantidad_en_stock} unidades).')
        else:
            messages.success(request, f'✅ {producto.nombre} agregado al carrito.')
        
        request.session['carrito'] = carrito
        request.session.modified = True
        
        return redirect('inventario:carrito_compra')
    
    return redirect('inventario:catalogo_productos')


@login_required(login_url='inventario:login')
def eliminar_del_carrito(request, producto_id):
    """Eliminar producto del carrito"""
    carrito = request.session.get('carrito', {})
    producto_id_str = str(producto_id)
    
    if producto_id_str in carrito:
        del carrito[producto_id_str]
        request.session['carrito'] = carrito
        request.session.modified = True
        messages.info(request, 'Producto eliminado del carrito.')
    
    return redirect('inventario:carrito_compra')


@login_required(login_url='inventario:login')
@transaction.atomic
def confirmar_compra(request):
    """Confirmar y procesar la compra"""
    if not puede_comprar(request.user):
        messages.error(request, '❌ Los administradores y estilistas no pueden realizar compras.')
        return redirect('inventario:catalogo_productos')
    
    if request.method == 'POST':
        carrito = request.session.get('carrito', {})
        
        if not carrito:
            messages.error(request, '❌ El carrito está vacío.')
            return redirect('inventario:catalogo_productos')
        
        # Calcular totales
        subtotal = Decimal('0.00')
        items = []
        
        for producto_id, cantidad in carrito.items():
            try:
                producto = Producto.objects.get(id=producto_id)
                
                # Verificar stock
                if producto.cantidad_en_stock < cantidad:
                    messages.error(request, f'❌ Stock insuficiente para {producto.nombre}.')
                    return redirect('inventario:carrito_compra')
                
                precio = producto.precio
                subtotal_item = precio * cantidad
                subtotal += subtotal_item
                
                items.append({
                    'producto': producto,
                    'cantidad': cantidad,
                    'precio_unitario': precio,
                    'subtotal': subtotal_item
                })
            except Producto.DoesNotExist:
                continue
        
        # Verificar descuento por cumpleaños (solo para clientes)
        tiene_descuento = False
        porcentaje_descuento = Decimal('0')
        if es_cliente(request.user) and hasattr(request.user, 'perfil') and request.user.perfil.tiene_cumpleaños_hoy():
            tiene_descuento = True
            porcentaje_descuento = Decimal('20')
        
        descuento = subtotal * (porcentaje_descuento / Decimal('100'))
        total = subtotal - descuento
        
        # Crear la compra
        compra = Compra.objects.create(
            cliente=request.user,
            descuento_cumpleaños=tiene_descuento,
            porcentaje_descuento=porcentaje_descuento,
            subtotal=subtotal,
            total=total,
            estado='completada'
        )
        
        # Crear items de compra y actualizar stock
        for item in items:
            ItemCompra.objects.create(
                compra=compra,
                producto=item['producto'],
                cantidad=item['cantidad'],
                precio_unitario=item['precio_unitario'],
                subtotal=item['subtotal']
            )
            
            # Actualizar stock
            item['producto'].cantidad_en_stock -= item['cantidad']
            item['producto'].save()
        
        # Limpiar carrito
        request.session['carrito'] = {}
        request.session.modified = True
        
        mensaje = f'✅ ¡Compra realizada exitosamente! Total: ${total}'
        if tiene_descuento:
            mensaje += f' 🎉 ¡Se aplicó un {porcentaje_descuento}% de descuento por tu cumpleaños!'
        
        messages.success(request, mensaje)
        return redirect('inventario:detalle_compra', compra_id=compra.id)
    
    return redirect('inventario:carrito_compra')


@login_required(login_url='inventario:login')
def detalle_compra(request, compra_id):
    """Vista para ver el detalle de una compra"""
    compra = get_object_or_404(Compra, id=compra_id)
    
    # Verificar que el usuario sea el dueño de la compra o admin
    if compra.cliente != request.user and not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, '❌ No tienes permiso para ver esta compra.')
        return redirect('inventario:mis_compras')
    
    items = compra.items.all()
    
    context = {
        'compra': compra,
        'items': items
    }
    
    return render(request, 'inventario/detalle_compra.html', context)


@login_required(login_url='inventario:login')
def mis_compras(request):
    """Vista para ver el historial de compras del usuario"""
    compras = Compra.objects.filter(cliente=request.user)
    
    context = {
        'compras': compras
    }
    
    return render(request, 'inventario/mis_compras.html', context)


# ==================== VISTAS DE GESTIÓN DE USUARIOS ====================

def admin_requerido_usuarios(function):
    """Decorador para verificar que el usuario sea administrador"""
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Debes iniciar sesión para acceder a esta función.')
            return redirect('inventario:login')
        if not es_administrador(request.user):
            messages.error(request, '❌ Acceso denegado. Solo los administradores pueden realizar esta acción.')
            return redirect('inventario:landing')
        return function(request, *args, **kwargs)
    return wrap


@admin_requerido_usuarios
def listar_usuarios(request):
    """Vista para listar TODOS los usuarios (Empleados, Clientes y Sin Rol)"""
    # Obtener búsqueda si existe
    query = request.GET.get('q', '')
    
    # Obtener TODOS los usuarios
    if query:
        usuarios = User.objects.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).order_by('-date_joined')
    else:
        usuarios = User.objects.all().order_by('-date_joined')
    
    # Agregar información de grupo a cada usuario
    usuarios_con_info = []
    for usuario in usuarios:
        grupos = usuario.groups.all()
        rol = grupos.first().name if grupos.exists() else 'Sin Rol'
        
        usuarios_con_info.append({
            'usuario': usuario,
            'rol': rol,
            'tiene_perfil_colaborador': hasattr(usuario, 'perfil_colaborador')
        })
    
    # Contar totales por rol
    total_usuarios = usuarios.count()
    total_administradores = usuarios.filter(groups__name='Administrador').distinct().count()
    total_estilistas = usuarios.filter(groups__name='Estilista').distinct().count()
    total_clientes = usuarios.filter(groups__name='Cliente').distinct().count()
    sin_rol = usuarios.filter(groups__isnull=True).count()
    usuarios_activos = usuarios.filter(is_active=True).count()
    
    context = {
        'usuarios_con_info': usuarios_con_info,
        'total_usuarios': total_usuarios,
        'total_administradores': total_administradores,
        'total_estilistas': total_estilistas,
        'total_clientes': total_clientes,
        'sin_rol': sin_rol,
        'usuarios_activos': usuarios_activos,
        'busqueda': query,
    }
    
    return render(request, 'inventario/usuarios/listar_usuarios.html', context)


@admin_requerido_usuarios
def editar_usuario(request, user_id):
    """Vista para editar información de un usuario y cambiar su rol"""
    usuario = get_object_or_404(User, id=user_id)
    
    # Prevenir que el admin se edite a sí mismo
    if usuario == request.user:
        messages.warning(request, '⚠️ No puedes editar tu propio rol. Pide a otro administrador que lo haga.')
        return redirect('inventario:listar_usuarios')
    
    # Obtener rol actual
    grupos = usuario.groups.all()
    rol_actual = grupos.first().name if grupos.exists() else 'Cliente'
    
    if request.method == 'POST':
        form_basico = EditarUsuarioBasicoForm(request.POST, instance=usuario)
        form_rol = CambiarRolForm(request.POST)
        
        if form_basico.is_valid() and form_rol.is_valid():
            # Guardar información básica
            form_basico.save()
            
            # Cambiar rol
            nuevo_rol = form_rol.cleaned_data['rol']
            usuario.groups.clear()
            grupo = Group.objects.get(name=nuevo_rol)
            usuario.groups.add(grupo)
            
            # Actualizar is_staff según el rol
            # Solo Administradores y Estilistas tienen is_staff=True
            if nuevo_rol in ['Administrador', 'Estilista']:
                usuario.is_staff = True
            else:  # Cliente
                usuario.is_staff = False
            
            # Solo Administradores tienen is_superuser
            if nuevo_rol == 'Administrador':
                usuario.is_superuser = True
            else:
                usuario.is_superuser = False
            
            usuario.save()
            
            messages.success(request, f'✅ Usuario {usuario.username} actualizado. Rol: {nuevo_rol}')
            return redirect('inventario:listar_usuarios')
    else:
        form_basico = EditarUsuarioBasicoForm(instance=usuario)
        form_rol = CambiarRolForm(initial={'rol': rol_actual})
    
    context = {
        'usuario_editado': usuario,
        'form_basico': form_basico,
        'form_rol': form_rol,
        'rol_actual': rol_actual
    }
    
    return render(request, 'inventario/usuarios/editar_usuario.html', context)


@admin_requerido_usuarios
def gestionar_colaborador(request, user_id):
    """Vista para gestionar datos de colaborador (Estilista/Recepcionista)"""
    usuario = get_object_or_404(User, id=user_id)
    
    # Verificar que sea estilista
    if not es_estilista(usuario):
        messages.error(request, '❌ Este usuario no es un estilista o recepcionista.')
        return redirect('inventario:listar_usuarios')
    
    # Obtener o crear perfil de colaborador
    perfil_colaborador, created = PerfilColaborador.objects.get_or_create(user=usuario)
    
    if request.method == 'POST':
        form = PerfilColaboradorForm(request.POST, instance=perfil_colaborador)
        if form.is_valid():
            form.save()
            messages.success(request, f'✅ Información de {usuario.get_full_name()} actualizada correctamente.')
            return redirect('inventario:listar_usuarios')
    else:
        form = PerfilColaboradorForm(instance=perfil_colaborador)
    
    context = {
        'usuario': usuario,
        'form': form,
        'perfil_colaborador': perfil_colaborador
    }
    
    return render(request, 'inventario/usuarios/gestionar_colaborador.html', context)


@admin_requerido_usuarios
def gestionar_roles_usuarios(request):
    """Vista para gestionar roles de todas las cuentas registradas"""
    query = request.GET.get('q', '')
    
    # Obtener SOLO usuarios SIN ROL (que no pertenecen a ningún grupo)
    usuarios_sin_rol = User.objects.filter(groups__isnull=True).order_by('-date_joined')
    
    # Filtrar por búsqueda si existe
    if query:
        usuarios_sin_rol = usuarios_sin_rol.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
    
    # Contar totales de todos los usuarios (para estadísticas)
    total_usuarios = User.objects.count()
    total_administradores = User.objects.filter(groups__name='Administrador').count()
    total_estilistas = User.objects.filter(groups__name='Estilista').count()
    total_clientes = User.objects.filter(groups__name='Cliente').count()
    sin_rol = usuarios_sin_rol.count()
    
    context = {
        'usuarios': usuarios_sin_rol,
        'busqueda': query,
        'total_usuarios': total_usuarios,
        'total_admin': total_administradores,
        'total_estilista': total_estilistas,
        'total_cliente': total_clientes,
        'sin_rol': sin_rol,
    }
    
    return render(request, 'inventario/usuarios/gestionar_roles.html', context)


@admin_requerido_usuarios
def asignar_rol_rapido(request, user_id):
    """Vista para asignar rol rápidamente desde la lista"""
    usuario = get_object_or_404(User, id=user_id)
    
    # Prevenir que el admin se cambie su propio rol
    if usuario == request.user:
        messages.warning(request, '⚠️ No puedes cambiar tu propio rol.')
        return redirect('inventario:gestionar_roles_usuarios')
    
    if request.method == 'POST':
        nuevo_rol = request.POST.get('rol')
        
        if nuevo_rol in ['Administrador', 'Estilista', 'Cliente']:
            # Limpiar grupos actuales
            usuario.groups.clear()
            
            # Asignar nuevo grupo
            grupo = Group.objects.get(name=nuevo_rol)
            usuario.groups.add(grupo)
            
            # Actualizar is_staff y is_superuser
            if nuevo_rol in ['Administrador', 'Estilista']:
                usuario.is_staff = True
            else:  # Cliente
                usuario.is_staff = False
            
            if nuevo_rol == 'Administrador':
                usuario.is_superuser = True
            else:
                usuario.is_superuser = False
            
            usuario.save()
            
            messages.success(request, f'✅ Rol de {usuario.username} cambiado a {nuevo_rol}')
        else:
            messages.error(request, '❌ Rol inválido')
    
    return redirect('inventario:gestionar_roles_usuarios')