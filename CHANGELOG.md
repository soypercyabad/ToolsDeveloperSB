# Novedades - Versión 1.8.19

## ✨ Lo Nuevo

- **Módulo AWS Secrets**: Nueva herramienta para buscar, visualizar y modificar secretos directamente en AWS Secrets Manager.

- **Módulo Restore**: Se mejoró la exportación de datos en formato imagen. Anteriormente, se exportaba la tabla completa; ahora, mediante casillas de selección, el usuario puede elegir únicamente las filas que desea incluir en la exportación.

- **Módulo Info Consultoras (Datos de Consultora)**: Nueva interfaz moderna con pestañas dinámicas para consultar Datos, Estado, Cuenta, Facturado, Paquete Documentario y Pedido.

- **Consulta y Gestión de Pedidos**: Nueva vista con visualización detallada en múltiples tablas y opción para eliminar pedidos de forma segura por campaña.

- **Módulo Upselling**: Nueva funcionalidad integrada para gestionar y visualizar campañas de Upselling directamente desde la herramienta.

- **Módulo Admin Permisos**: Nueva administración de permisos de usuarios por perfil y base de datos, con carga asíncrona y validación previa de datos.

- **Vista Reserva**: Nueva sección para revisar logs de reservas realizadas por usuarios.

- **Actualizador Automático Premium**: Nueva experiencia de actualización con interfaz de progreso, descarga automática y reinicio de la aplicación sin pasos adicionales.

- **Sistema de Notificaciones Toast**: Implementación de notificaciones modernas no bloqueantes para mostrar mensajes de éxito, advertencia y error.

- **Nuevo Diseño Unificado (Theme Premium)**: Rediseño visual completo basado en CustomTkinter con estilos centralizados, tipografía Poppins, nuevos colores, componentes reutilizables e íconos renovados.


## 🚀 Mejoras

- **Mejoras de Seguridad**: Se realizaron mejoras en la seguridad de la aplicación.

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