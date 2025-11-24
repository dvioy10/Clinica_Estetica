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


class BuscarClienteViewTest(TestCase):
    """Pruebas para la vista de buscar cliente"""
    
    def setUp(self):
        from django.contrib.auth.models import Group
        
        # Crear grupos
        self.grupo_admin = Group.objects.create(name='Administrador')
        self.grupo_cliente = Group.objects.create(name='Cliente')
        self.grupo_estilista = Group.objects.create(name='Estilista')
        
        # Crear usuario administrador
        self.admin = User.objects.create_user(
            username='admin_test',
            password='admin123',
            is_staff=True,
            is_superuser=True
        )
        self.admin.groups.add(self.grupo_admin)
        
        # Crear clientes de prueba
        self.cliente1 = User.objects.create_user(
            username='cliente1',
            password='test123',
            first_name='Juan',
            last_name='Pérez',
            email='juan@test.com'
        )
        self.cliente1.groups.add(self.grupo_cliente)
        
        self.cliente2 = User.objects.create_user(
            username='cliente2',
            password='test123',
            first_name='María',
            last_name='González',
            email='maria@test.com'
        )
        self.cliente2.groups.add(self.grupo_cliente)
        
        # Crear un estilista (no debería aparecer en búsqueda)
        self.estilista = User.objects.create_user(
            username='estilista1',
            password='test123',
            first_name='Carlos',
            last_name='López',
            is_staff=False
        )
        self.estilista.groups.add(self.grupo_estilista)
        
        # Crear producto para consumos
        self.producto = Producto.objects.create(
            nombre='Shampoo Test',
            tipo='Producto',
            descripcion='Shampoo de prueba',
            precio=Decimal('25.00'),
            cantidad_en_stock=100
        )
        
        # Crear servicio y consumos para cliente1
        self.servicio = Servicio.objects.create(
            cliente=self.cliente1,
            tipo_servicio='corte',
            descripcion='Corte de cabello',
            estilista=self.estilista
        )
        
        ProductoConsumido.objects.create(
            cliente=self.cliente1,
            producto=self.producto,
            cantidad=2,
            servicio=self.servicio,
            registrado_por=self.estilista
        )
        
        self.client = Client()
    
    def test_buscar_cliente_sin_autenticacion(self):
        """Verifica que usuarios no autenticados son redirigidos"""
        response = self.client.get(reverse('clientes:buscar_cliente'))
        self.assertEqual(response.status_code, 302)  # Redirección al login
    
    def test_buscar_cliente_sin_query(self):
        """Verifica que sin búsqueda no hay resultados"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(reverse('clientes:buscar_cliente'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Buscar Cliente')
        self.assertEqual(len(response.context['clientes']), 0)
    
    def test_buscar_cliente_por_nombre(self):
        """Verifica búsqueda de cliente por nombre"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'Juan'}
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 1)
        self.assertEqual(clientes.first().username, 'cliente1')
    
    def test_buscar_cliente_por_apellido(self):
        """Verifica búsqueda de cliente por apellido"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'González'}
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 1)
        self.assertEqual(clientes.first().username, 'cliente2')
    
    def test_buscar_cliente_por_username(self):
        """Verifica búsqueda de cliente por nombre de usuario"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'cliente1'}
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 1)
        self.assertEqual(clientes.first().username, 'cliente1')
    
    def test_buscar_cliente_por_email(self):
        """Verifica búsqueda de cliente por email"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'maria@test.com'}
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 1)
        self.assertEqual(clientes.first().email, 'maria@test.com')
    
    def test_buscar_no_incluye_estilistas(self):
        """Verifica que la búsqueda NO incluye estilistas"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'Carlos'}  # Nombre del estilista
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 0)  # No debe encontrar al estilista
    
    def test_buscar_cliente_case_insensitive(self):
        """Verifica que la búsqueda no distingue mayúsculas/minúsculas"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'juan'}  # Minúsculas
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 1)
    
    def test_buscar_cliente_con_detalles(self):
        """Verifica que se muestran detalles del cliente seleccionado"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'cliente1', 'cliente_id': self.cliente1.id}
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context['cliente_seleccionado'])
        self.assertEqual(response.context['cliente_seleccionado'].id, self.cliente1.id)
        
        # Verificar que se cargan los productos consumidos
        productos_consumidos = response.context['productos_consumidos']
        self.assertEqual(productos_consumidos.count(), 1)
        
        # Verificar cálculo del total gastado
        total_gastado = response.context['total_gastado']
        self.assertEqual(total_gastado, Decimal('50.00'))  # 2 productos * 25.00
    
    def test_buscar_cliente_id_invalido(self):
        """Verifica que un ID de cliente inválido devuelve 404"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'test', 'cliente_id': 99999}
        )
        
        self.assertEqual(response.status_code, 404)
    
    def test_buscar_multiples_resultados(self):
        """Verifica búsqueda que retorna múltiples resultados"""
        self.client.login(username='admin_test', password='admin123')
        response = self.client.get(
            reverse('clientes:buscar_cliente'),
            {'q': 'cliente'}  # Debería encontrar cliente1 y cliente2
        )
        
        self.assertEqual(response.status_code, 200)
        clientes = response.context['clientes']
        self.assertEqual(clientes.count(), 2)




