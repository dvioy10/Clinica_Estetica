from django.db import models
from django.contrib.auth.models import User
from gestion_inventario.models import Producto


class Cliente(models.Model):
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    telefono = models.CharField(max_length=15)
    email = models.EmailField(unique=True)
    direccion = models.TextField(blank=True, null=True)
    fecha_nacimiento = models.DateField(blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)
    notas = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-fecha_registro']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def __str__(self):
        return f"{self.nombre} {self.apellido}"

    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class CatalogoServicio(models.Model):
    """Catálogo de servicios disponibles que los clientes pueden solicitar"""
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    duracion_estimada = models.IntegerField(help_text="Duración en minutos")
    imagen = models.ImageField(upload_to='servicios/', blank=True, null=True)
    activo = models.BooleanField(default=True)
    categoria = models.CharField(max_length=50, choices=[
        ('cabello', 'Cabello'),
        ('uñas', 'Uñas'),
        ('facial', 'Facial'),
        ('corporal', 'Corporal'),
        ('maquillaje', 'Maquillaje'),
        ('otro', 'Otro'),
    ])
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['categoria', 'nombre']
        verbose_name = 'Servicio del Catálogo'
        verbose_name_plural = 'Catálogo de Servicios'

    def __str__(self):
        return f"{self.nombre} - ${self.precio}"


class Servicio(models.Model):
    TIPOS_SERVICIO = [
        ('corte', 'Corte'),
        ('tinte', 'Tinte'),
        ('permanente', 'Permanente'),
        ('alisado', 'Alisado'),
        ('tratamiento', 'Tratamiento'),
        ('peinado', 'Peinado'),
        ('manicure', 'Manicure'),
        ('pedicure', 'Pedicure'),
        ('maquillaje', 'Maquillaje'),
        ('depilacion', 'Depilación'),
        ('otro', 'Otro'),
    ]
    
    cliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='servicios')
    tipo_servicio = models.CharField(max_length=20, choices=TIPOS_SERVICIO)
    descripcion = models.TextField(blank=True, null=True)
    fecha_servicio = models.DateTimeField(auto_now_add=True)
    estilista = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='servicios_realizados')
    completado = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-fecha_servicio']
        verbose_name = 'Servicio'
        verbose_name_plural = 'Servicios'
    
    def __str__(self):
        return f"{self.get_tipo_servicio_display()} - {self.cliente.username} ({self.fecha_servicio.strftime('%d/%m/%Y')})"
    
    def total(self):
        return sum([pc.total() for pc in self.productos_consumidos.all()])


class ProductoConsumido(models.Model):
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, related_name='productos_consumidos', null=True, blank=True)
    cliente = models.ForeignKey(User, on_delete=models.CASCADE, related_name='productos_consumidos')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField(default=1)
    fecha_consumo = models.DateTimeField(auto_now_add=True)
    notas = models.TextField(blank=True, null=True)
    registrado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='registros_realizados')

    class Meta:
        ordering = ['-fecha_consumo']
        verbose_name = 'Producto Consumido'
        verbose_name_plural = 'Productos Consumidos'

    def __str__(self):
        return f"{self.cliente.username} - {self.producto.nombre} ({self.cantidad})"

    def total(self):
        return self.producto.precio * self.cantidad
