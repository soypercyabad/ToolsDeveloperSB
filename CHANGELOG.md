# Novedades - Versión 1.8.15

## 🚀 Mejoras y Seguridad

- **Seguridad en Repositorio**: Eliminación de datos sensibles del historial de Git y del archivo `.env.example`, implementando inyección segura de secretos a través de GitHub Actions.
- **Flujo de CI/CD Modernizado**: Actualización del archivo de configuración del flujo de integración para utilizar secretos cifrados nativos de GitHub.

## 🐛 Correcciones

- **Corrección de Bloqueo al Conectar**: Se solucionó un problema en la vista de selección de servidor (`ServerSelectionView.py`) donde la interfaz se quedaba permanentemente en "Conectando..." en caso de error o de ausencia de variables críticas como `PAQ_LINK`. Ahora el botón de conexión se restablece correctamente y se muestra el mensaje de error correspondiente.
- **Solución a Ventanas Invisibles en Producción**: 
  - Se reordenó la destrucción de la ventana de selección de servidor (`ServerSelectionView`) para que ocurra *antes* de instanciar la nueva vista, evitando que CustomTkinter la considere como 'master' y la destruya automáticamente.
  - Se mantuvo una referencia de la vista en `LaunchView` para evitar que el recolector de basura (garbage collector) de Python elimine y cierre la ventana de `OrigenPedidoView` de forma inmediata al abrirla.
- **Validación de Versiones Robusta**: Corrección de posibles errores de tipo estático y excepciones por referencias nulas en el módulo de validación de versión (`validateVersion.py`).
- **Codificación de Consola Segura**: Reemplazo de caracteres Unicode como el checkmark en los prints del sistema por sus equivalentes ASCII (`[OK]` y `[ERROR]`), previniendo errores de decodificación `UnicodeEncodeError` en terminales de Windows estándar.

---

# Novedades - Versión 1.8.12

## ✨ Lo Nuevo

- **Módulo Info Consultoras (Datos de Consultora)**: Nueva interfaz moderna con pestañas dinámicas para consultar Datos, Estado, Cuenta, Facturado, Paquete Documentario y Pedido.

- **Consulta y Gestión de Pedidos**: Nueva vista con visualización detallada en múltiples tablas y opción para eliminar pedidos de forma segura por campaña.

- **Módulo Upselling**: Nueva funcionalidad integrada para gestionar y visualizar campañas de Upselling directamente desde la herramienta.

- **Módulo Admin Permisos**: Nueva administración de permisos de usuarios por perfil y base de datos, con carga asíncrona y validación previa de datos.

- **Vista Reserva**: Nueva sección para revisar logs de reservas realizadas por usuarios.

- **Actualizador Automático Premium**: Nueva experiencia de actualización con interfaz de progreso, descarga automática y reinicio de la aplicación sin pasos adicionales.

- **Sistema de Notificaciones Toast**: Implementación de notificaciones modernas no bloqueantes para mostrar mensajes de éxito, advertencia y error.

- **Nuevo Diseño Unificado (Theme Premium)**: Rediseño visual completo basado en CustomTkinter con estilos centralizados, tipografía Poppins, nuevos colores, componentes reutilizables e íconos renovados.


## 🚀 Mejoras

- **Arquitectura Vista-Controlador**: Refactorización del proyecto hacia clases modulares para mejorar mantenimiento, escalabilidad y organización del código.

- **Componente de Tabla Unificado (DataTable)**: Nuevo motor optimizado para carga rápida de datos, mejor rendimiento con grandes volúmenes de registros, soporte de eventos y desplazamiento fluido.

- **Gestión Dinámica y Segura de Servidores**: Centralización de conexiones a bases de datos y entornos, incluyendo cifrado del archivo de configuración y reintentos automáticos ante fallos temporales.

- **Sistema de Logging y Diagnóstico**: Registro centralizado de eventos de la aplicación en entorno local (%APPDATA%) con rotación de archivos para facilitar soporte y depuración.

- **Botón "Copiar SQL" en múltiples vistas**: Nuevo acceso rápido para copiar consultas SQL al portapapeles con confirmación mediante notificación toast.

- **Mejor experiencia Multiventana**:
  - Centrado inteligente en configuraciones multimonitor.
  - Mejor manejo de ventanas emergentes y diálogos.
  - Prevención de clics accidentales mediante overlays internos.

- **Optimización visual del Menú Principal**: Actualización de tarjetas, estilos e íconos de módulos con recursos de mayor calidad.

- **Optimización de Compilación y Distribución**: Mejoras en el flujo CI/CD, empaquetado con PyInstaller y administración del archivo.


## 🐛 Correcciones

- Solucionado problema de posicionamiento y visibilidad de notificaciones toast en pantallas con escalado al 125%.

- Eliminados parpadeos visuales ("black screens") al redimensionar la aplicación.

- Corregidos casos donde ventanas modales podían quedar ocultas detrás de la ventana principal.

- Eliminadas notificaciones duplicadas al exportar información desde algunas vistas.

- Corrección de carga de íconos.

- Ajustes en carga de tipografías y recursos visuales.

- Limpieza de dependencias obsoletas, código redundante y optimizaciones generales para mejorar estabilidad y rendimiento.