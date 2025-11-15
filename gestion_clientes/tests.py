from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from gestion_inventario.models import Producto
from .models import Cliente, Servicio, ProductoConsumido
from decimal import Decimal


class ClienteModelTest(TestCase):
    """Pruebas unitarias para el modelo Cliente"""
    
    def setUp(self):
        self.cliente = Cliente.objects.create(
            nombre="Juan",
            apellido="Pérez",
            telefono="1234567890",
            email="juan@test.com"
        )
    
    def test_cliente_creation(self):
        """Verifica que un cliente se crea correctamente"""
        self.assertEqual(self.cliente.nombre, "Juan")
        self.assertEqual(self.cliente.apellido, "Pérez")
        self.assertEqual(self.cliente.email, "juan@test.com")
    
    def test_cliente_str(self):
        """Verifica el método __str__ del cliente"""
        self.assertEqual(str(self.cliente), "Juan Pérez")
    
    def test_cliente_activo_por_defecto(self):
        """Verifica que un cliente esté activo por defecto"""
        self.assertTrue(self.cliente.activo)


class ServicioModelTest(TestCase):
    """Pruebas unitarias para el modelo Servicio"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='cliente_test',
            password='test123'
        )
        self.estilista = User.objects.create_user(
            username='estilista_test',
            password='test123',
            is_staff=False
        )
        self.servicio = Servicio.objects.create(
            cliente=self.user,
            tipo_servicio='corte',
            descripcion='Corte de cabello',
            estilista=self.estilista
        )
    
    def test_servicio_creation(self):
        """Verifica que un servicio se crea correctamente"""
        self.assertEqual(self.servicio.tipo_servicio, 'corte')
        self.assertEqual(self.servicio.cliente, self.user)
        self.assertEqual(self.servicio.estilista, self.estilista)
        self.assertFalse(self.servicio.completado)
    
    def test_servicio_str(self):
        """Verifica el método __str__ del servicio"""
        # El __str__ incluye la fecha, así que solo verificamos que contiene los elementos clave
        servicio_str = str(self.servicio)
        self.assertIn('Corte', servicio_str)
        self.assertIn(self.user.username, servicio_str)
    
    def test_servicio_total_inicial(self):
        """Verifica que el total inicial es cero"""
        self.assertEqual(self.servicio.total(), Decimal('0'))


class EstilistaWorkflowTest(TestCase):
    """Pruebas de integración para el flujo de trabajo del estilista"""
    
    def setUp(self):
        # Crear estilista
        self.estilista = User.objects.create_user(
            username='estilista_workflow',
            password='test123',
            is_staff=False
        )
        
        # Crear cliente
        self.cliente = User.objects.create_user(
            username='cliente_workflow',
            password='test123',
            is_staff=False
        )
        
        # Crear productos
        self.producto1 = Producto.objects.create(
            nombre="Shampoo",
            precio=Decimal('20.00'),
            cantidad_en_stock=100
        )
        self.producto2 = Producto.objects.create(
            nombre="Tinte",
            precio=Decimal('45.00'),
            cantidad_en_stock=5  # Bajo mínimo
        )
        
        self.client = Client()
        self.client.login(username='estilista_workflow', password='test123')
    
    def test_estilista_puede_buscar_clientes(self):
        """Verifica que estilista puede buscar clientes"""
        response = self.client.get(reverse('clientes:buscar_cliente_servicio'))
        self.assertEqual(response.status_code, 200)
    
    def test_estilista_puede_ver_productos_bajo_minimo(self):
        """Verifica que estilista puede ver productos con stock bajo"""
        response = self.client.get(reverse('clientes:productos_bajo_minimo'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tinte')  # Debe aparecer porque tiene stock <= 10
    
    def test_estilista_puede_iniciar_servicio(self):
        """Verifica que estilista puede iniciar un servicio"""
        response = self.client.post(reverse('clientes:iniciar_servicio', args=[self.cliente.id]), {
            'tipo_servicio': 'corte',
            'descripcion': 'Corte básico'
        })
        self.assertEqual(Servicio.objects.filter(cliente=self.cliente).count(), 1)
    
    def test_registrar_productos_reduce_stock(self):
        """Verifica que registrar productos reduce el stock"""
        # Crear servicio
        servicio = Servicio.objects.create(
            cliente=self.cliente,
            tipo_servicio='corte',
            estilista=self.estilista
        )
        
        stock_inicial = self.producto1.cantidad_en_stock
        
        # Registrar producto consumido
        response = self.client.post(reverse('clientes:registrar_productos_servicio', args=[servicio.id]), {
            'producto_id': self.producto1.id,
            'cantidad': 2
        })
        
        # Verificar reducción de stock
        self.producto1.refresh_from_db()
        self.assertEqual(self.producto1.cantidad_en_stock, stock_inicial - 2)
    
    def test_finalizar_servicio(self):
        """Verifica que se puede finalizar un servicio"""
        # Crear servicio con productos
        servicio = Servicio.objects.create(
            cliente=self.cliente,
            tipo_servicio='tinte',
            estilista=self.estilista
        )
        
        ProductoConsumido.objects.create(
            cliente=self.cliente,
            producto=self.producto1,
            cantidad=1,
            servicio=servicio,
            registrado_por=self.estilista
        )
        
        # Finalizar servicio
        response = self.client.post(reverse('clientes:finalizar_servicio', args=[servicio.id]))
        
        servicio.refresh_from_db()
        self.assertTrue(servicio.completado)
    
    def test_estilista_puede_ver_sus_servicios(self):
        """Verifica que estilista puede ver su historial de servicios"""
        # Crear servicio
        Servicio.objects.create(
            cliente=self.cliente,
            tipo_servicio='corte',
            estilista=self.estilista,
            completado=True
        )
        
        response = self.client.get(reverse('clientes:mis_servicios'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Corte')  # Verifica que aparece el tipo de servicio


class ProductoConsumidoTest(TestCase):
    """Pruebas para el modelo ProductoConsumido"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='test', password='test123')
        self.estilista = User.objects.create_user(username='estilista', password='test123')
        self.producto = Producto.objects.create(
            nombre="Test Producto",
            precio=Decimal('30.00'),
            cantidad_en_stock=50
        )
        self.servicio = Servicio.objects.create(
            cliente=self.user,
            tipo_servicio='corte',
            estilista=self.estilista
        )
    
    def test_producto_consumido_calcula_total(self):
        """Verifica que el total se calcula correctamente"""
        consumo = ProductoConsumido.objects.create(
            cliente=self.user,
            producto=self.producto,
            cantidad=3,
            servicio=self.servicio,
            registrado_por=self.estilista
        )
        
        self.assertEqual(consumo.total(), Decimal('90.00'))
    
    def test_servicio_calcula_total_productos(self):
        """Verifica que el servicio calcula el total de todos los productos"""
        ProductoConsumido.objects.create(
            cliente=self.user,
            producto=self.producto,
            cantidad=2,
            servicio=self.servicio,
            registrado_por=self.estilista
        )
        
        ProductoConsumido.objects.create(
            cliente=self.user,
            producto=self.producto,
            cantidad=1,
            servicio=self.servicio,
            registrado_por=self.estilista
        )
        
        total_esperado = Decimal('90.00')  # 2*30 + 1*30
        self.assertEqual(self.servicio.total(), total_esperado)



