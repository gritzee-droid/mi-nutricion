# Escuela de Diabetes Grecia García — Cloudflare

Proyecto independiente sin dependencias de Render para alojamiento, sesiones, logotipo o base de datos. El enlace a Mi alimentación después del alta educativa sigue llevando a la app de nutrición existente.

## Publicar con Workers Free

1. Iniciar sesión en https://dash.cloudflare.com/ y abrir Workers & Pages > Create application > importar GitHub.
2. Autorizar el repositorio gritzee-droid/mi-nutricion.
3. Elegir la rama de producción escuela-diabetes, directorio raíz cloudflare-escuela, nombre escuela-diabetes-grecia. Comando de build vacío, comando de deploy npx wrangler deploy. Mantener Workers Free. D1 se aprovisiona desde wrangler.jsonc, si la cuenta admite aprovisionamiento automático.
4. En Settings > Variables and Secrets del Worker, añadir un Secret llamado ADMIN_KEY con una contraseña aleatoria privada de al menos 20 caracteres. No incluirla en GitHub ni compartirla por chat.
5. En Bindings, comprobar que DB esté enlazado a D1. Si no se aprovisionó, crear D1 gratuito y vincularlo con nombre DB. Las tablas se inicializan en el primer acceso privado.
6. Abrir la URL workers.dev, probar con alias ficticio, iniciar sesión docente, crear un acceso, autorizar lecciones, ingresar en una ventana privada como consultante y comprobar que el progreso se guarda y que /panel y /clase/0 no están disponibles para el consultante.
7. Revisar privacidad, seguridad, contenido clínico y retención de datos antes de registrar personas reales. No almacenar expedientes, diagnósticos ni glucemias. Mantener copia de respaldo periódica y limitar accesos.

No es necesario un dominio comprado. No activar Workers Paid. El material de los otros seis comportamientos requiere revisión profesional antes de impartir. Las credenciales no están incorporadas al código.

La sintaxis del Worker y de los scripts de las 9 vistas de consultantes, 9 presentaciones y demostración fue comprobada; aún falta una prueba de extremo a extremo en Cloudflare con D1 real.
