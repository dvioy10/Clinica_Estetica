from django import forms
from django.contrib.auth.models import User, Group
from .models import PerfilColaborador


class CambiarRolForm(forms.Form):
    """Formulario para cambiar el rol de un usuario"""
    ROLES_CHOICES = [
        ('Cliente', 'Cliente'),
        ('Estilista', 'Estilista'),
        ('Administrador', 'Administrador'),
    ]
    
    rol = forms.ChoiceField(
        choices=ROLES_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
        }),
        label='Rol del Usuario'
    )


class PerfilColaboradorForm(forms.ModelForm):
    """Formulario para gestionar datos de colaboradores (Estilistas/Recepcionistas)"""
    
    class Meta:
        model = PerfilColaborador
        fields = ['cargo', 'salario', 'fecha_contratacion', 'horario', 'especialidad', 'notas', 'activo']
        widgets = {
            'cargo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Estilista Senior'
            }),
            'salario': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01'
            }),
            'fecha_contratacion': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'horario': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Lunes a Viernes 9am-6pm'
            }),
            'especialidad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Colorimetría, Corte, Manicure'
            }),
            'notas': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales sobre el colaborador'
            }),
            'activo': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'cargo': 'Cargo',
            'salario': 'Salario Mensual',
            'fecha_contratacion': 'Fecha de Contratación',
            'horario': 'Horario de Trabajo',
            'especialidad': 'Especialidad',
            'notas': 'Notas Adicionales',
            'activo': 'Activo'
        }


class EditarUsuarioBasicoForm(forms.ModelForm):
    """Formulario para editar información básica de usuario"""
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_active']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellido'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'correo@ejemplo.com'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Correo Electrónico',
            'is_active': 'Usuario Activo'
        }
