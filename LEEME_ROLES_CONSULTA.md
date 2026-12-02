# Actualización: roles de solo consulta

**Politécnico Profesor Plinio Martínez — Sistema de Calificaciones**

Agrega tres opciones a **Administración de usuarios → Crear usuario → Rol**:

- Psicólogo/a (solo consulta)
- Coordinador/a (solo consulta)
- Vinculadora (solo consulta)

Cada uno puede consultar fichas de estudiantes y docentes, matrículas, secciones,
asignaciones, notas MINERD, módulos RA, boletines acumulativos, definitivos y actas.
Los formularios muestran su contenido con campos bloqueados y sin botones de guardar.

## Protección real

La aplicación **deniega en el servidor** las operaciones POST, PUT, PATCH y DELETE
de las tres clases de cuentas, incluso si se envía la petición manualmente.
Solo permite POST a `/auth/logout` para cerrar la sesión.
No se permite entrar a Administración de usuarios, restablecer contraseñas ni promover matrículas.
Los permisos existentes de administradores, docentes, estudiantes y personal autorizado no cambian.

## Instalación

1. Detén Flask con Ctrl+C.
2. Haz una copia del proyecto y de `instance/calificaciones.db`.
3. Extrae el ZIP en la carpeta `politecnico_calificaciones` conservando
   las carpetas `scripts` y `tests`. **No reemplaces los archivos del proyecto manualmente.**
4. Abre PowerShell en la carpeta del proyecto y ejecuta:

   .\\.venv\\Scripts\\python.exe scripts\\instalar_roles_consulta.py

   El comando anterior SOLO comprueba la compatibilidad; no escribe cambios.

5. Si muestra `VERIFICACIÓN CORRECTA`, ejecuta:

   .\\.venv\\Scripts\\python.exe scripts\\instalar_roles_consulta.py --aplicar

6. Ejecuta las pruebas:

   .\\.venv\\Scripts\\python.exe -m pytest -q

7. Reinicia Flask:

   .\\.venv\\Scripts\\python.exe run.py

Los archivos modificados se respaldan en `respaldos_roles_consulta/`.
Si el instalador dice que un archivo no coincide con la versión esperada, **se detiene sin cambiar nada**.
Envía ese mensaje para adaptar la corrección a tu instalación.

## Comprobación funcional

Como administrador: crea una cuenta de prueba, elige uno de los tres roles y
completa una contraseña segura. Luego inicia sesión con esa cuenta y prueba:
- Consultar estudiantes, maestros, matrículas, calificaciones y reportes.
- Comprobar que no haya botones para guardar notas ni matrículas.
- Confirmar que la ruta de Administración de usuarios devuelve acceso denegado.
- Cerrar sesión normalmente.

## Datos y compatibilidad

No se ejecuta `init-db`, no se añaden columnas y no se modifica SQLite.
Las cuentas nuevas son registros que tú crearás desde el panel administrativo;
el instalador NO crea cuentas ni cambia contraseñas.
El ZIP no incluye `.env`, base de datos ni fichas de estudiantes.

Se probó sobre `proyecto(2).zip` con la actualización del Acta Final incorporada:
**68 pruebas aprobadas y 15 advertencias**. La prueba definitiva debe ejecutarse
también con los archivos actuales de tu computadora.
