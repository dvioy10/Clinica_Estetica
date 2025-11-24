from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, Sum
from django.contrib.auth.models import User, Group
from django.contrib.auth.decorators import login_required
from .models import Cliente, ProductoConsumido, Servicio, CatalogoServicio
from .forms import ClienteForm, ProductoConsumidoForm
from gestion_inventario.models import Producto


# Decorador personalizado para verificar si es admin
def admin_requerido(function):
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Debes iniciar sesión para acceder a esta función.')
            return redirect('inventario:login')
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, '❌ Acceso denegado. Solo los administradores pueden realizar esta acción.')
            return redirect('inventario:landing')
        return function(request, *args, **kwargs)
    return wrap


# Decorador para verificar que el usuario sea estilista (autenticado pero no staff ni cliente común)
# Para diferenciar estilistas de clientes comunes, verificamos que tengan servicios realizados
def estilista_requerido(function):
    def wrap(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Debes iniciar sesión para acceder a esta función.')
            return redirect('inventario:login')
        # Un estilista es alguien que no es staff/superuser pero puede realizar servicios
        # Los clientes comunes solo pueden ser receptores de servicios
        if request.user.is_staff or request.user.is_superuser:
            messages.info(request, 'Los administradores deben usar la sección de gestión de clientes.')
            return redirect('clientes:lista_clientes')
        return function(request, *args, **kwargs)
    return wrap
    return wrap


@admin_requerido
def lista_clientes(request):
    """Vista para listar todos los usuarios con rol de Cliente"""
    query = request.GET.get('q', '')
    
    # Obtener el grupo de Cliente
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    
    # Filtrar solo usuarios que pertenecen al grupo Cliente
    if grupo_cliente:
        if query:
            clientes = User.objects.filter(groups=grupo_cliente).filter(
                Q(username__icontains=query) |
                Q(email__icontains=query) |
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query)
            )
        else:
            clientes = User.objects.filter(groups=grupo_cliente)
    else:
        clientes = User.objects.none()
    
    # Calcular estadísticas
    total_clientes = clientes.count()
    clientes_activos = clientes.filter(is_active=True).count()
    clientes_inactivos = clientes.filter(is_active=False).count()
    
    context = {
        'clientes': clientes,
        'query': query,
        'total_clientes': total_clientes,
        'clientes_activos': clientes_activos,
        'clientes_inactivos': clientes_inactivos,
    }
    return render(request, 'clientes/lista_clientes.html', context)


@admin_requerido
def detalle_cliente(request, cliente_id):
    """Vista para ver el detalle de un usuario cliente"""
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    cliente = get_object_or_404(User, id=cliente_id, groups=grupo_cliente)
    return render(request, 'clientes/detalle_cliente.html', {'cliente': cliente})


@admin_requerido
def modificar_cliente(request, cliente_id):
    """Vista para modificar el estado de un cliente"""
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    cliente = get_object_or_404(User, id=cliente_id, groups=grupo_cliente)
    if request.method == 'POST':
        # Cambiar estado activo/inactivo
        cliente.is_active = not cliente.is_active
        cliente.save()
        estado = "activado" if cliente.is_active else "desactivado"
        messages.success(request, f'¡Cliente "{cliente.username}" {estado} exitosamente!')
        return redirect('clientes:lista_clientes')
    return render(request, 'clientes/modificar_cliente.html', {'cliente': cliente})


@admin_requerido
def eliminar_cliente(request, cliente_id):
    """Vista para eliminar un usuario cliente"""
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    cliente = get_object_or_404(User, id=cliente_id, groups=grupo_cliente)
    if request.method == 'POST':
        nombre = cliente.username
        cliente.delete()
        messages.warning(request, f'Cliente "{nombre}" eliminado correctamente.')
        return redirect('clientes:lista_clientes')
    return render(request, 'clientes/eliminar_cliente.html', {'cliente': cliente})


# ============= NUEVAS FUNCIONES =============

@admin_requerido
def lista_productos_catalogo(request):
    """Vista para consultar la lista de productos disponibles"""
    query = request.GET.get('q', '')
    
    if query:
        productos = Producto.objects.filter(
            Q(nombre__icontains=query) |
            Q(tipo__icontains=query) |
            Q(descripcion__icontains=query)
        )
    else:
        productos = Producto.objects.all()
    
    context = {
        'productos': productos,
        'query': query,
        'total_productos': productos.count(),
    }
    return render(request, 'clientes/lista_productos.html', context)


@admin_requerido
def registrar_producto_consumido(request):
    """Vista para registrar productos consumidos por un cliente"""
    if request.method == 'POST':
        form = ProductoConsumidoForm(request.POST)
        if form.is_valid():
            producto_consumido = form.save(commit=False)
            producto_consumido.registrado_por = request.user
            
            # Verificar si hay stock suficiente
            producto = producto_consumido.producto
            if producto.cantidad_en_stock >= producto_consumido.cantidad:
                # Reducir stock
                producto.cantidad_en_stock -= producto_consumido.cantidad
                producto.save()
                
                producto_consumido.save()
                messages.success(request, f'¡Producto "{producto.nombre}" registrado para {producto_consumido.cliente.username}!')
                return redirect('clientes:historial_consumos')
            else:
                messages.error(request, f'❌ Stock insuficiente. Solo hay {producto.cantidad_en_stock} unidades disponibles.')
    else:
        form = ProductoConsumidoForm()
    
    return render(request, 'clientes/registrar_consumo.html', {'form': form})


@admin_requerido
def historial_consumos(request):
    """Vista para ver el historial de productos consumidos"""
    query = request.GET.get('q', '')
    
    if query:
        consumos = ProductoConsumido.objects.filter(
            Q(cliente__username__icontains=query) |
            Q(producto__nombre__icontains=query)
        )
    else:
        consumos = ProductoConsumido.objects.all()
    
    # Calcular total facturado
    total_facturado = sum([consumo.total() for consumo in consumos])
    
    context = {
        'consumos': consumos,
        'query': query,
        'total_consumos': consumos.count(),
        'total_facturado': total_facturado,
    }
    return render(request, 'clientes/historial_consumos.html', context)


@admin_requerido
def buscar_cliente(request):
    """Vista para buscar un cliente existente y ver su información"""
    query = request.GET.get('q', '')
    cliente_seleccionado = None
    productos_consumidos = []
    total_gastado = 0
    
    # Obtener el grupo de Cliente
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    
    if query and grupo_cliente:
        # Buscar clientes solo del grupo Cliente
        clientes = User.objects.filter(groups=grupo_cliente).filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
        
        # Si hay un cliente_id en el GET, mostrar sus detalles
        cliente_id = request.GET.get('cliente_id')
        if cliente_id:
            cliente_seleccionado = get_object_or_404(User, id=cliente_id, groups=grupo_cliente)
            productos_consumidos = ProductoConsumido.objects.filter(cliente=cliente_seleccionado)
            total_gastado = sum([p.total() for p in productos_consumidos])
    else:
        clientes = []
    
    context = {
        'clientes': clientes,
        'query': query,
        'cliente_seleccionado': cliente_seleccionado,
        'productos_consumidos': productos_consumidos,
        'total_gastado': total_gastado,
    }
    return render(request, 'clientes/buscar_cliente.html', context)


# ============= VISTAS PARA ESTILISTAS =============

@estilista_requerido
def productos_bajo_minimo(request):
    """Vista para estilistas: Ver productos con stock bajo el mínimo"""
    productos_bajos = Producto.objects.filter(cantidad_en_stock__lte=10).order_by('cantidad_en_stock')
    
    context = {
        'productos': productos_bajos,
        'total_productos_bajos': productos_bajos.count(),
    }
    return render(request, 'estilista/productos_bajo_minimo.html', context)


@estilista_requerido
def buscar_cliente_servicio(request):
    """Vista para estilistas: Buscar cliente para iniciar servicio"""
    query = request.GET.get('q', '')
    clientes = []
    
    # Obtener el grupo de Cliente
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    
    if query and grupo_cliente:
        clientes = User.objects.filter(groups=grupo_cliente).filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
    
    context = {
        'clientes': clientes,
        'query': query,
    }
    return render(request, 'estilista/buscar_cliente_servicio.html', context)


@estilista_requerido
def iniciar_servicio(request, cliente_id):
    """Vista para estilistas: Iniciar un nuevo servicio"""
    grupo_cliente = Group.objects.filter(name='Cliente').first()
    cliente = get_object_or_404(User, id=cliente_id, groups=grupo_cliente)
    
    if request.method == 'POST':
        tipo_servicio = request.POST.get('tipo_servicio')
        descripcion = request.POST.get('descripcion', '')
        
        servicio = Servicio.objects.create(
            cliente=cliente,
            tipo_servicio=tipo_servicio,
            descripcion=descripcion,
            estilista=request.user
        )
        
        messages.success(request, f'¡Servicio iniciado para {cliente.username}!')
        return redirect('clientes:registrar_productos_servicio', servicio_id=servicio.id)
    
    context = {
        'cliente': cliente,
        'tipos_servicio': Servicio.TIPOS_SERVICIO,
    }
    return render(request, 'estilista/iniciar_servicio.html', context)


@estilista_requerido
def registrar_productos_servicio(request, servicio_id):
    """Vista para estilistas: Registrar productos usados en un servicio"""
    servicio = get_object_or_404(Servicio, id=servicio_id)
    productos = Producto.objects.filter(cantidad_en_stock__gt=0)
    productos_agregados = ProductoConsumido.objects.filter(servicio=servicio)
    
    if request.method == 'POST':
        producto_id = request.POST.get('producto_id')
        cantidad = int(request.POST.get('cantidad', 1))
        
        producto = get_object_or_404(Producto, id=producto_id)
        
        if producto.cantidad_en_stock >= cantidad:
            # Crear registro de producto consumido
            ProductoConsumido.objects.create(
                servicio=servicio,
                cliente=servicio.cliente,
                producto=producto,
                cantidad=cantidad,
                registrado_por=request.user
            )
            
            # Reducir stock
            producto.cantidad_en_stock -= cantidad
            producto.save()
            
            messages.success(request, f'¡Producto "{producto.nombre}" agregado al servicio!')
            return redirect('clientes:registrar_productos_servicio', servicio_id=servicio.id)
        else:
            messages.error(request, f'❌ Stock insuficiente. Solo hay {producto.cantidad_en_stock} unidades.')
    
    total_servicio = sum([pc.total() for pc in productos_agregados])
    
    context = {
        'servicio': servicio,
        'productos': productos,
        'productos_agregados': productos_agregados,
        'total_servicio': total_servicio,
    }
    return render(request, 'estilista/registrar_productos_servicio.html', context)


@estilista_requerido
def finalizar_servicio(request, servicio_id):
    """Vista para estilistas: Finalizar un servicio"""
    servicio = get_object_or_404(Servicio, id=servicio_id)
    
    if request.method == 'POST':
        servicio.completado = True
        servicio.save()
        messages.success(request, '¡Servicio completado exitosamente!')
        return redirect('clientes:mis_servicios')
    
    productos_usados = ProductoConsumido.objects.filter(servicio=servicio)
    total = sum([pc.total() for pc in productos_usados])
    
    context = {
        'servicio': servicio,
        'productos_usados': productos_usados,
        'total': total,
    }
    return render(request, 'estilista/finalizar_servicio.html', context)


@estilista_requerido
def mis_servicios(request):
    """Vista para estilistas: Ver historial de servicios realizados"""
    servicios = Servicio.objects.filter(estilista=request.user).order_by('-fecha_servicio')
    
    context = {
        'servicios': servicios,
        'total_servicios': servicios.count(),
        'servicios_completados': servicios.filter(completado=True).count(),
        'servicios_pendientes': servicios.filter(completado=False).count(),
    }
    return render(request, 'estilista/mis_servicios.html', context)


@login_required
def mis_servicios_cliente(request):
    """Vista para clientes: Ver historial de servicios recibidos"""
    # Solo mostrar si NO es estilista ni admin
    if request.user.is_staff or request.user.is_superuser or 'estilista' in request.user.username.lower():
        messages.info(request, 'Esta sección es solo para clientes.')
        return redirect('inventario:landing')
    
    # Obtener servicios donde el usuario es el cliente
    servicios = Servicio.objects.filter(cliente=request.user).order_by('-fecha_servicio')
    
    # Estadísticas
    total_servicios = servicios.count()
    servicios_completados = servicios.filter(completado=True).count()
    servicios_pendientes = servicios.filter(completado=False).count()
    
    context = {
        'servicios': servicios,
        'total_servicios': total_servicios,
        'servicios_completados': servicios_completados,
        'servicios_pendientes': servicios_pendientes,
    }
    return render(request, 'clientes/mis_servicios_cliente.html', context)


@login_required
def catalogo_servicios(request):
    """Vista para clientes: Ver catálogo de servicios disponibles"""
    categoria = request.GET.get('categoria', '')
    
    servicios = CatalogoServicio.objects.filter(activo=True)
    
    if categoria:
        servicios = servicios.filter(categoria=categoria)
    
    # Obtener opciones de categoría del modelo
    categorias_choices = CatalogoServicio._meta.get_field('categoria').choices
    
    context = {
        'servicios': servicios,
        'categorias_choices': categorias_choices,
        'categoria_actual': categoria,
    }
    return render(request, 'clientes/catalogo_servicios.html', context)


