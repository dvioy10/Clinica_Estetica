from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class PerfilUsuario(models.Model):
    """Perfil extendido de usuario para almacenar información adicional"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    fecha_nacimiento = models.DateField(blank=True, null=True)
    telefono = models.CharField(max_length=15, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    
    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuarios'
    
    def __str__(self):
        return f"Perfil de {self.user.username}"
    
    def tiene_cumpleaños_hoy(self):
        """Verifica si el usuario cumple años hoy"""
        from datetime import date
        if self.fecha_nacimiento:
            hoy = date.today()
            return (self.fecha_nacimiento.day == hoy.day and 
                   self.fecha_nacimiento.month == hoy.month)
        return False


@receiver(post_save, sender=User)
def crear_perfil_usuario(sender, instance, created, **kwargs):
    """Crear perfil automáticamente cuando se crea un usuario"""
    if created:
        PerfilUsuario.objects.create(user=instance)


@receiver(post_save, sender=User)
def guardar_perfil_usuario(sender, instance, **kwargs):
    """Guardar perfil cuando se guarda el usuario"""
    if hasattr(instance, 'perfil'):
        instance.perfil.save()


class PerfilColaborador(models.Model):
    """Perfil extendido para estilistas y recepcionistas"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil_colaborador')
    cargo = models.CharField(max_length=100, blank=True, null=True, help_text="Ej: Estilista Senior, Recepcionista")
    salario = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    fecha_contratacion = models.DateField(blank=True, null=True)
    horario = models.CharField(max_length=200, blank=True, null=True, help_text="Ej: Lunes a Viernes 9am-6pm")
    especialidad = models.CharField(max_length=200, blank=True, null=True, help_text="Ej: Colorimetría, Corte, Manicure")
    notas = models.TextField(blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Perfil de Colaborador'
        verbose_name_plural = 'Perfiles de Colaboradores'
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.cargo or 'Colaborador'}"


class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=50)
    descripcion = models.TextField()
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad_en_stock = models.IntegerField()
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)

    def __str__(self):
        return self.nombre


class Compra(models.Model):
    """Modelo para registrar las compras de productos por clientes"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
    ]
    
    cliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='compras')
    fecha_compra = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='completada')
    descuento_cumpleaños = models.BooleanField(default=False)
    porcentaje_descuento = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    notas = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_compra']
        verbose_name = 'Compra'
        verbose_name_plural = 'Compras'
    
    def __str__(self):
        return f"Compra #{self.id} - {self.cliente.username} - ${self.total}"


class ItemCompra(models.Model):
    """Productos individuales dentro de una compra"""
    compra = models.ForeignKey(Compra, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        verbose_name = 'Item de Compra'
        verbose_name_plural = 'Items de Compra'
    
    def __str__(self):
        return f"{self.producto.nombre} x{self.cantidad}"
    
    def calcular_subtotal(self):
        return self.precio_unitario * self.cantidad