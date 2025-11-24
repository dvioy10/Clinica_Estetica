from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from gestion_inventario.models import Producto


class Command(BaseCommand):
    help = 'Crea los grupos de usuarios y asigna permisos'

    def handle(self, *args, **kwargs):
        # Crear grupos
        grupo_admin, created = Group.objects.get_or_create(name='Administrador')
        grupo_estilista, created = Group.objects.get_or_create(name='Estilista')
        grupo_cliente, created = Group.objects.get_or_create(name='Cliente')

        self.stdout.write(self.style.SUCCESS('Grupos creados exitosamente'))
        self.stdout.write(f'- Administrador')
        self.stdout.write(f'- Estilista')
        self.stdout.write(f'- Cliente')
