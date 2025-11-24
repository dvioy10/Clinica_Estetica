from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group


class Command(BaseCommand):
    help = 'Asigna grupos a usuarios existentes'

    def handle(self, *args, **kwargs):
        # Obtener o crear grupos
        grupo_admin, _ = Group.objects.get_or_create(name='Administrador')
        grupo_estilista, _ = Group.objects.get_or_create(name='Estilista')
        grupo_cliente, _ = Group.objects.get_or_create(name='Cliente')

        # Asignar grupos según nombres de usuario
        usuarios_asignados = 0
        
        for user in User.objects.all():
            # Limpiar grupos previos
            user.groups.clear()
            
            # Superusuarios → Administrador
            if user.is_superuser:
                user.groups.add(grupo_admin)
                self.stdout.write(f'✓ {user.username} → Administrador')
                usuarios_asignados += 1
            
            # Usuarios con "estilista" en el nombre → Estilista
            elif 'estilista' in user.username.lower():
                user.groups.add(grupo_estilista)
                self.stdout.write(f'✓ {user.username} → Estilista')
                usuarios_asignados += 1
            
            # Usuarios con "recepcionista" en el nombre → Estilista
            elif 'recepcionista' in user.username.lower():
                user.groups.add(grupo_estilista)
                self.stdout.write(f'✓ {user.username} → Estilista')
                usuarios_asignados += 1
            
            # Resto → Cliente
            else:
                user.groups.add(grupo_cliente)
                self.stdout.write(f'✓ {user.username} → Cliente')
                usuarios_asignados += 1

        self.stdout.write(self.style.SUCCESS(f'\n¡{usuarios_asignados} usuarios actualizados exitosamente!'))
