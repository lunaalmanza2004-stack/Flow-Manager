# FlowManager — Automatizador de Procesos Internos (Demo)

Aplicación demo hecha en **Python** con **Flask** para gestionar flujos internos de solicitudes, aprobaciones y entregas.

Incluye:

- Gestión sencilla de solicitudes de material u otros procesos internos.
- Roles básicos:
  - **admin**
  - **solicitante**
  - **aprobador**
  - **almacen**
- Áreas de trabajo y tipos de flujo de ejemplo.
- Diseño limpio en blanco con acentos en naranja y topbar negro.

---

## Requisitos

- **Python 3.10** o superior (recomendado 3.10–3.12).
- `pip` instalado y funcionando.

---

## Instalación (paso a paso en VS Code)

1. Descomprime la carpeta `flowmanager` donde prefieras.
2. Abre **Visual Studio Code** y selecciona `Archivo > Abrir carpeta...` y elige la carpeta `flowmanager`.
3. (Opcional pero recomendado) Crea un entorno virtual:

   En la terminal integrada de VS Code:

   ```bash
   python -m venv .venv
   ```

   Luego actívalo:

   - **Windows (PowerShell)**

     ```bash
     .venv\Scripts\Activate.ps1
     ```

   - **Linux / macOS**

     ```bash
     source .venv/bin/activate
     ```

4. Instala las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

5. Ejecuta la aplicación:

   ```bash
   python app.py
   ```

6. Abre tu navegador y ve a:

   - http://127.0.0.1:5000/

---

## Usuarios de ejemplo

Al arrancar por primera vez, la app crea automáticamente datos de demo:

- **Admin**
  - Usuario: `admin@demo.com`
  - Password: `admin123`
- **Solicitante**
  - Usuario: `juan@demo.com`
  - Password: `juan123`
- **Aprobador**
  - Usuario: `ana@demo.com`
  - Password: `ana123`
- **Almacén**
  - Usuario: `carlos@demo.com`
  - Password: `carlos123`

> ⚠️ Importante: Las contraseñas se guardan en texto plano solo por simplicidad de demo.  
> No usar este enfoque en producción.

---

## Flujo de ejemplo (Solicitud de material)

1. Inicia sesión como **Solicitante** (`juan@demo.com`).
2. Crea una **nueva solicitud** indicando:
   - Título
   - (Opcional) Material y cantidad
   - Área responsable
   - Aprobador
3. El estado inicial será **PENDIENTE**.
4. Inicia sesión como **Aprobador** (`ana@demo.com`):
   - Ve a la lista de solicitudes.
   - Abre el detalle y pulsa **Aprobar** o **Rechazar**.
5. Si se aprueba, el estado pasa a **APROBADA**.
6. Inicia sesión como **Almacén** (`carlos@demo.com`):
   - Ve las solicitudes aprobadas.
   - Abre el detalle y pulsa **Registrar entrega**.
7. El estado cambia a **ENTREGADA**, completando el flujo.

---

## Estructura del proyecto

```text
flowmanager/
├─ app.py             # App principal Flask + modelos + rutas
├─ requirements.txt   # Dependencias de Python
├─ README.md          # Este archivo
├─ templates/         # Plantillas HTML (Jinja2)
│  ├─ base.html
│  ├─ login.html
│  ├─ dashboard.html
│  ├─ requests.html
│  ├─ new_request.html
│  ├─ request_detail.html
│  ├─ admin_users.html
│  ├─ admin_areas.html
│  └─ admin_flows.html
└─ static/
   ├─ css/
   │  └─ style.css    # Estilos (fondo blanco, topbar negro y acentos naranjas)
   └─ js/
      └─ main.js
```

---

## Notas

- La app usa **SQLite** automáticamente (`flowmanager.db` en la carpeta raíz).
- El sistema de roles es muy simple y está pensado para demostración.
- Puedes extender los modelos, agregar más campos y pantallas según tus necesidades.
