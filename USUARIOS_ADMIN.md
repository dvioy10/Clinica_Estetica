# 🔐 Gestión de Usuarios - Clínica Estética

## Tipos de Usuarios

### 👤 Usuario Normal
- **Permisos:** Solo puede ver el inventario (lectura)
- **Registro:** Mediante `/registro/`
- **Características:**
  - Ve todos los productos
  - No puede agregar, editar o eliminar productos
  - Mensaje: "Solo administradores" en acciones

### 👨‍💼 Usuario Administrador
- **Permisos:** Control total del sistema
- **Identificación:** Badge "Admin" en el navbar
- **Características:**
  - Puede ver, agregar, editar y eliminar productos
  - Puede actualizar stock
  - Acceso al panel de administración Django
  - Botones de acción visibles en la tabla

---

## 🔧 Cómo Convertir un Usuario en Administrador

### Opción 1: Desde el Panel de Django Admin

1. Inicia sesión como superusuario en: `http://127.0.0.1:8000/admin/`
2. Ve a **Usuarios** (Users)
3. Selecciona el usuario que quieres hacer administrador
4. Marca las casillas:
   - ✅ **"Estado de staff"** (Staff status)
   - ✅ **"Estado de superusuario"** (Superuser status) - Opcional
5. Guarda los cambios

### Opción 2: Usando Django Shell

```bash
# Abre el shell de Django
python manage.py shell

# Ejecuta los siguientes comandos:
from django.contrib.auth.models import User

# Opción A: Hacer staff (recomendado para administradores)
user = User.objects.get(username='nombre_usuario')
user.is_staff = True
user.save()

# Opción B: Hacer superusuario (control total)
user = User.objects.get(username='nombre_usuario')
user.is_staff = True
user.is_superuser = True
user.save()
```

### Opción 3: Crear Superusuario desde Cero

```bash
python manage.py createsuperuser
```
Sigue las instrucciones en pantalla.

---

## 📋 Verificar Permisos de un Usuario

### Desde Django Shell:
```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User

# Ver todos los usuarios
User.objects.all()

# Verificar permisos de un usuario específico
user = User.objects.get(username='nombre_usuario')
print(f"Es staff: {user.is_staff}")
print(f"Es superuser: {user.is_superuser}")
```

---

## 🎯 Diferencias entre Staff y Superuser

| Característica | Staff | Superuser |
|---------------|-------|-----------|
| Gestión de productos | ✅ | ✅ |
| Acceso al panel admin | ✅ | ✅ |
| Permisos totales Django | ❌ | ✅ |
| Crear otros administradores | ❌ | ✅ |

**Recomendación:** Para administradores de inventario, solo marca `is_staff=True`.

---

## 🚨 Revocar Permisos de Administrador

```python
from django.contrib.auth.models import User

user = User.objects.get(username='nombre_usuario')
user.is_staff = False
user.is_superuser = False
user.save()
```

---

## 📝 Ejemplo Práctico

### Crear un administrador de inventario:
```bash
# Paso 1: El usuario se registra normalmente en /registro/
# Paso 2: Convertirlo en staff

python manage.py shell
```

```python
from django.contrib.auth.models import User

# Buscar el usuario
usuario = User.objects.get(username='juan_perez')

# Convertir en staff
usuario.is_staff = True
usuario.save()

print(f"✅ {usuario.username} es ahora administrador!")
```

---

## 🔒 Seguridad

- ✅ Usuarios normales NO pueden acceder a funciones de administración
- ✅ Redirección automática con mensaje de error si intentan acceder
- ✅ Botones de acción ocultos para usuarios normales
- ✅ Validación en el backend (no solo frontend)
