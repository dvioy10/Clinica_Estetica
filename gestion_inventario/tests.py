from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Producto
from decimal import Decimal


class ProductoModelTest(TestCase):
    """Pruebas unitarias para el modelo Producto"""
    
    def setUp(self):
        """Configuración inicial para cada prueba"""
        self.producto = Producto.objects.create(
            nombre="Shampoo Test",
            descripcion="Producto de prueba",
            precio=Decimal('25.50'),
            cantidad_en_stock=100
        )
    
    def test_producto_creation(self):
        """Verifica que un producto se crea correctamente"""
        self.assertEqual(self.producto.nombre, "Shampoo Test")
        self.assertEqual(self.producto.precio, Decimal('25.50'))
        self.assertEqual(self.producto.cantidad_en_stock, 100)
    
    def test_producto_str(self):
        """Verifica el método __str__ del producto"""
        self.assertEqual(str(self.producto), "Shampoo Test")
    
    def test_stock_reduction(self):
        """Verifica que el stock se reduce correctamente"""
        stock_inicial = self.producto.cantidad_en_stock
        self.producto.cantidad_en_stock -= 10
        self.producto.save()
        self.assertEqual(self.producto.cantidad_en_stock, stock_inicial - 10)


class InventarioViewsTest(TestCase):
    """Pruebas de integración para vistas de inventario"""
    
    def setUp(self):
        """Configuración inicial: crear usuarios y productos"""
        # Crear usuario admin
        self.admin = User.objects.create_user(
            username='admin_test',
            password='admin123',
            is_staff=True
        )
        
        # Crear usuario estilista (no admin)
        self.estilista = User.objects.create_user(
            username='estilista_test',
            password='estilista123',
            is_staff=False
        )
        
        # Crear producto de prueba
        self.producto = Producto.objects.create(
            nombre="Tinte Test",
            tipo="Cosmético",
            descripcion="Tinte de prueba",
            precio=Decimal('45.00'),
            cantidad_en_stock=50
        )
        
        self.client = Client()
    
    def test_inventario_requiere_login(self):
        """Verifica que inventario requiere autenticación"""
        response = self.client.get(reverse('inventario:index'))
        self.assertEqual(response.status_code, 302)  # Redirección
        # Verifica que redirige a una página de autenticación o inicio
        self.assertTrue(response.url in ['/accounts/login/', '/login/', '/'])
    
    def test_admin_puede_ver_inventario(self):
        """Verifica que admin puede acceder al inventario"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(reverse('inventario:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tinte Test')
    
    def test_estilista_puede_ver_catalogo(self):
        """Verifica que estilista puede ver el catálogo"""
        self.client.login(username='estilista_test', password='estilista123')
        response = self.client.get(reverse('inventario:catalogo_productos'))
        self.assertEqual(response.status_code, 200)
    
    def test_estilista_no_puede_agregar_producto(self):
        """Verifica que estilista no puede agregar productos"""
        self.client.login(username='estilista_test', password='estilista123')
        response = self.client.get(reverse('inventario:agregar_producto'))
        self.assertEqual(response.status_code, 302)  # Redirección
        self.assertIn('catalogo', response.url)
    
    def test_admin_puede_agregar_producto(self):
        """Verifica que admin puede agregar productos"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.post(reverse('inventario:agregar_producto'), {
            'nombre': 'Nuevo Producto',
            'tipo': 'Cosmético',
            'descripcion': 'Descripción de prueba',
            'precio': '30.00',
            'cantidad_en_stock': '20'
        })
        self.assertEqual(Producto.objects.filter(nombre='Nuevo Producto').count(), 1)
    
    def test_admin_puede_modificar_producto(self):
        """Verifica que admin puede modificar productos"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.post(reverse('inventario:modificar_producto', args=[self.producto.id]), {
            'nombre': 'Tinte Modificado',
            'tipo': self.producto.tipo,
            'descripcion': self.producto.descripcion,
            'precio': '50.00',
            'cantidad_en_stock': '60'
        })
        producto_modificado = Producto.objects.get(id=self.producto.id)
        self.assertEqual(producto_modificado.nombre, 'Tinte Modificado')
        self.assertEqual(producto_modificado.precio, Decimal('50.00'))
    
    def test_admin_puede_eliminar_producto(self):
        """Verifica que admin puede eliminar productos"""
        self.client.login(username='admin_test', password='admin123')
        producto_id = self.producto.id
        response = self.client.post(reverse('inventario:eliminar_producto', args=[producto_id]))
        self.assertEqual(Producto.objects.filter(id=producto_id).count(), 0)
    
    def test_busqueda_productos(self):
        """Verifica que la búsqueda de productos funciona"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(reverse('inventario:index') + '?query=Tinte')
        self.assertContains(response, 'Tinte Test')


class DecoradorAdminTest(TestCase):
    """Pruebas para el decorador admin_requerido"""
    
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_dec',
            password='admin123',
            is_staff=True
        )
        self.estilista = User.objects.create_user(
            username='estilista_dec',
            password='estilista123',
            is_staff=False
        )
        self.client = Client()
    
    def test_decorador_bloquea_no_admin(self):
        """Verifica que el decorador bloquea a usuarios no admin"""
        self.client.login(username='estilista_dec', password='estilista123')
        response = self.client.get(reverse('inventario:agregar_producto'))
        self.assertEqual(response.status_code, 302)
    
    def test_decorador_permite_admin(self):
        """Verifica que el decorador permite acceso a admins"""
        self.client.login(username='admin_dec', password='admin123')
        response = self.client.get(reverse('inventario:agregar_producto'))
        self.assertEqual(response.status_code, 200)



