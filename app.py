from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message

# =========================
# Configuración básica
# =========================

app = Flask(__name__)
app.config["SECRET_KEY"] = "cambia-esta-clave-en-produccion"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///flowmanager.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# ---------- CONFIGURACIÓN DE CORREO ----------
# Para que envíe correos reales, tendrás que configurar estos valores.
# Mientras tanto, si MAIL_SERVER está vacío, los correos se "simulan" en la consola.

# EJEMPLO (Gmail):
# app.config["MAIL_SERVER"] = "smtp.gmail.com"
# app.config["MAIL_PORT"] = 587
# app.config["MAIL_USE_TLS"] = True
# app.config["MAIL_USERNAME"] = "tu_correo@gmail.com"
# app.config["MAIL_PASSWORD"] = "tu_app_password_o_password"
# app.config["MAIL_DEFAULT_SENDER"] = ("FlowManager", "tu_correo@gmail.com")

# Por defecto, todo vacío → modo demo (muestra emails en consola).
app.config.setdefault("MAIL_SERVER", "")
app.config.setdefault("MAIL_PORT", 587)
app.config.setdefault("MAIL_USE_TLS", True)
app.config.setdefault("MAIL_USERNAME", "")
app.config.setdefault("MAIL_PASSWORD", "")
app.config.setdefault("MAIL_DEFAULT_SENDER", ("FlowManager", "no-reply@flowmanager.local"))

db = SQLAlchemy(app)
mail = Mail(app)


# =========================
# Modelos
# =========================

class Area(db.Model):
    __tablename__ = "areas"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.String(255))

    users = db.relationship("User", back_populates="area")
    flow_types = db.relationship("FlowType", back_populates="area")
    requests = db.relationship("Request", back_populates="area")

    def __repr__(self):
        return f"<Area {self.nombre}>"


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password = db.Column(db.String(120), nullable=False)  # Demo: texto plano (NO producción)
    rol = db.Column(db.String(50), nullable=False, default="solicitante")  # solicitante, aprobador, almacen, admin

    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"))
    area = db.relationship("Area", back_populates="users")

    solicitudes_creadas = db.relationship("Request", back_populates="solicitante",
                                          foreign_keys="Request.solicitante_id")
    solicitudes_aprobadas = db.relationship("Request", back_populates="aprobador",
                                            foreign_keys="Request.aprobador_id")

    def __repr__(self):
        return f"<User {self.email} ({self.rol})>"


class FlowType(db.Model):
    __tablename__ = "flow_types"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.String(255))

    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"))
    area = db.relationship("Area", back_populates="flow_types")

    requests = db.relationship("Request", back_populates="flow_type")

    def __repr__(self):
        return f"<FlowType {self.nombre}>"


class Request(db.Model):
    __tablename__ = "requests"
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    material = db.Column(db.String(150), nullable=True)
    cantidad = db.Column(db.Integer, nullable=True)

    estado = db.Column(db.String(50), nullable=False, default="PENDIENTE")  # PENDIENTE, APROBADA, RECHAZADA, ENTREGADA
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    solicitante_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    solicitante = db.relationship("User", back_populates="solicitudes_creadas", foreign_keys=[solicitante_id])

    aprobador_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    aprobador = db.relationship("User", back_populates="solicitudes_aprobadas", foreign_keys=[aprobador_id])

    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False)
    area = db.relationship("Area", back_populates="requests")

    flow_type_id = db.Column(db.Integer, db.ForeignKey("flow_types.id"), nullable=True)
    flow_type = db.relationship("FlowType", back_populates="requests")

    def __repr__(self):
        return f"<Request {self.titulo} ({self.estado})>"


# =========================
# Utilidades
# =========================

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Por favor inicia sesión.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Por favor inicia sesión.", "warning")
                return redirect(url_for("login"))

            user = User.query.get(session["user_id"])
            if user is None or user.rol not in roles:
                flash("No tienes permisos para esta acción.", "danger")
                return redirect(url_for("dashboard"))

            return f(*args, **kwargs)
        return wrapper
    return decorator


def get_current_user():
    if "user_id" in session:
        return User.query.get(session["user_id"])
    return None


def send_email_safe(to, subject, body):
    """
    Envía un correo si MAIL_SERVER está configurado.
    Si no, solo imprime el contenido en consola (modo demo).
    """
    if not to:
        return

    if not app.config.get("MAIL_SERVER"):
        # Modo demo / sin configuración real de correo
        print("======== EMAIL SIMULADO ========")
        print("Para:", to)
        print("Asunto:", subject)
        print("Cuerpo:\n", body)
        print("===============================")
        return

    try:
        msg = Message(subject=subject, recipients=[to], body=body)
        mail.send(msg)
    except Exception as e:
        print("Error enviando correo:", e)


def seed_data():
    """Crea datos de ejemplo si la base está vacía."""
    if Area.query.first():
        return

    # Áreas
    compras = Area(nombre="Compras", descripcion="Gestión de compras de material.")
    sistemas = Area(nombre="Sistemas", descripcion="Soporte y hardware.")
    almacen = Area(nombre="Almacén", descripcion="Gestión de inventario y entregas.")
    rrhh = Area(nombre="Recursos Humanos", descripcion="Altas, bajas y vacaciones.")
    finanzas = Area(nombre="Finanzas", descripcion="Reembolsos, pagos y presupuestos.")
    operaciones = Area(nombre="Operaciones", descripcion="Operación diaria y logística.")
    db.session.add_all([compras, sistemas, almacen, rrhh, finanzas, operaciones])
    db.session.flush()

    # Usuarios demo
    admin = User(
        nombre="Admin General",
        email="admin@demo.com",
        password="admin123",
        rol="admin",
        area=compras,
    )
    solicitante = User(
        nombre="Juan Solicitante",
        email="juan@demo.com",
        password="juan123",
        rol="solicitante",
        area=sistemas,
    )
    aprobador = User(
        nombre="Ana Aprobadora",
        email="ana@demo.com",
        password="ana123",
        rol="aprobador",
        area=compras,
    )
    almacenero = User(
        nombre="Carlos Almacén",
        email="carlos@demo.com",
        password="carlos123",
        rol="almacen",
        area=almacen,
    )
    rrhh_user = User(
        nombre="Lucía RRHH",
        email="lucia@demo.com",
        password="lucia123",
        rol="aprobador",
        area=rrhh,
    )
    finanzas_user = User(
        nombre="Pablo Finanzas",
        email="pablo@demo.com",
        password="pablo123",
        rol="aprobador",
        area=finanzas,
    )
    db.session.add_all([admin, solicitante, aprobador, almacenero, rrhh_user, finanzas_user])
    db.session.flush()

    # Tipos de flujo
    flujo_material = FlowType(
        nombre="Solicitud de Material",
        descripcion="Flujo estándar para solicitar material a Almacén.",
        area=almacen,
    )
    flujo_acceso = FlowType(
        nombre="Alta de Usuario",
        descripcion="Creación de usuario de sistema para nuevo colaborador.",
        area=sistemas,
    )
    flujo_vacaciones = FlowType(
        nombre="Solicitud de Vacaciones",
        descripcion="Flujo para solicitar vacaciones al área de RRHH.",
        area=rrhh,
    )
    flujo_reembolso = FlowType(
        nombre="Reembolso de Gastos",
        descripcion="Flujo para solicitar reembolso de gastos al área de Finanzas.",
        area=finanzas,
    )
    db.session.add_all([flujo_material, flujo_acceso, flujo_vacaciones, flujo_reembolso])
    db.session.flush()

    # Solicitud de ejemplo
    req = Request(
        titulo="Compra de laptops para nuevos ingresos",
        descripcion="Se requieren 3 laptops para el área de Sistemas.",
        material="Laptop",
        cantidad=3,
        estado="PENDIENTE",
        solicitante=solicitante,
        aprobador=aprobador,
        area=compras,
        flow_type=flujo_material,
    )
    db.session.add(req)

    db.session.commit()
    print("Base de datos inicializada con datos demo.")


# =========================
# Rutas de autenticación
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email, password=password).first()
        if user:
            session["user_id"] = user.id
            flash(f"Bienvenido, {user.nombre}", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Usuario o contraseña incorrectos.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


# =========================
# Rutas principales
# =========================

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    user = get_current_user()
    total = Request.query.count()
    pendientes = Request.query.filter_by(estado="PENDIENTE").count()
    aprobadas = Request.query.filter_by(estado="APROBADA").count()
    rechazadas = Request.query.filter_by(estado="RECHAZADA").count()
    entregadas = Request.query.filter_by(estado="ENTREGADA").count()

    if user.rol == "solicitante":
        mis_solicitudes = Request.query.filter_by(solicitante_id=user.id).order_by(Request.creado_en.desc()).limit(5)
    elif user.rol == "aprobador":
        mis_solicitudes = Request.query.filter_by(aprobador_id=user.id).order_by(Request.creado_en.desc()).limit(5)
    elif user.rol == "almacen":
        mis_solicitudes = Request.query.filter(Request.estado == "APROBADA").order_by(Request.creado_en.desc()).limit(5)
    else:
        mis_solicitudes = Request.query.order_by(Request.creado_en.desc()).limit(5)

    return render_template(
        "dashboard.html",
        user=user,
        total=total,
        pendientes=pendientes,
        aprobadas=aprobadas,
        rechazadas=rechazadas,
        entregadas=entregadas,
        mis_solicitudes=mis_solicitudes,
    )


# =========================
# Solicitudes
# =========================

@app.route("/requests")
@login_required
def list_requests():
    user = get_current_user()
    estado = request.args.get("estado")

    query = Request.query

    if estado:
        query = query.filter_by(estado=estado)

    # Filtro según rol
    if user.rol == "solicitante":
        query = query.filter_by(solicitante_id=user.id)
    elif user.rol == "aprobador":
        query = query.filter_by(aprobador_id=user.id)
    elif user.rol == "almacen":
        query = query.filter(Request.estado.in_(["APROBADA", "ENTREGADA"]))

    solicitudes = query.order_by(Request.creado_en.desc()).all()
    return render_template("requests.html", solicitudes=solicitudes, user=user)


@app.route("/requests/new", methods=["GET", "POST"])
@login_required
def new_request():
    user = get_current_user()
    areas = Area.query.all()
    flow_types = FlowType.query.all()
    aprobadores = User.query.filter_by(rol="aprobador").all()

    if request.method == "POST":
        titulo = request.form.get("titulo")
        descripcion = request.form.get("descripcion")
        material = request.form.get("material")
        cantidad = request.form.get("cantidad") or None
        area_id = request.form.get("area_id")
        flow_type_id = request.form.get("flow_type_id") or None
        aprobador_id = request.form.get("aprobador_id") or None

        if not titulo or not area_id:
            flash("Título y área son obligatorios.", "danger")
            return render_template(
                "new_request.html",
                user=user,
                areas=areas,
                flow_types=flow_types,
                aprobadores=aprobadores,
            )

        nueva = Request(
            titulo=titulo,
            descripcion=descripcion,
            material=material,
            cantidad=int(cantidad) if cantidad else None,
            estado="PENDIENTE",
            solicitante_id=user.id,
            aprobador_id=int(aprobador_id) if aprobador_id else None,
            area_id=int(area_id),
            flow_type_id=int(flow_type_id) if flow_type_id else None,
        )

        db.session.add(nueva)
        db.session.commit()

        # Notificación a aprobador
        if nueva.aprobador:
            cuerpo = (
                f"Hola {nueva.aprobador.nombre},\n\n"
                f"Tienes una nueva solicitud pendiente:\n"
                f"- ID: {nueva.id}\n"
                f"- Título: {nueva.titulo}\n"
                f"- Solicitante: {nueva.solicitante.nombre}\n"
                f"- Área: {nueva.area.nombre}\n\n"
                f"Ingresa a FlowManager para revisarla."
            )
            send_email_safe(nueva.aprobador.email, f"[FlowManager] Nueva solicitud #{nueva.id}", cuerpo)

        flash("Solicitud creada. Se ha notificado al aprobador correspondiente (demo).", "success")
        return redirect(url_for("list_requests"))

    return render_template(
        "new_request.html",
        user=user,
        areas=areas,
        flow_types=flow_types,
        aprobadores=aprobadores,
    )


@app.route("/requests/<int:request_id>")
@login_required
def request_detail(request_id):
    user = get_current_user()
    solicitud = Request.query.get_or_404(request_id)
    return render_template("request_detail.html", solicitud=solicitud, user=user)


@app.route("/requests/<int:request_id>/approve", methods=["POST"])
@login_required
@role_required("aprobador", "admin")
def approve_request(request_id):
    solicitud = Request.query.get_or_404(request_id)
    if solicitud.estado != "PENDIENTE":
        flash("Solo se pueden aprobar solicitudes pendientes.", "warning")
        return redirect(url_for("request_detail", request_id=request_id))

    solicitud.estado = "APROBADA"
    db.session.commit()

    # Notificar a solicitante
    cuerpo_solicitante = (
        f"Hola {solicitud.solicitante.nombre},\n\n"
        f"Tu solicitud #{solicitud.id} ha sido APROBADA.\n\n"
        f"Título: {solicitud.titulo}\n"
        f"Área: {solicitud.area.nombre}\n\n"
        f"Ingresa a FlowManager para ver el detalle."
    )
    send_email_safe(solicitud.solicitante.email, f"[FlowManager] Solicitud #{solicitud.id} aprobada", cuerpo_solicitante)

    # Notificar a Almacén (todos los usuarios con rol 'almacen')
    almacen_users = User.query.filter_by(rol="almacen").all()
    for u in almacen_users:
        cuerpo_almacen = (
            f"Hola {u.nombre},\n\n"
            f"Hay una solicitud aprobada pendiente de entrega:\n"
            f"- ID: {solicitud.id}\n"
            f"- Título: {solicitud.titulo}\n"
            f"- Material: {solicitud.material or 'N/A'}\n"
            f"- Cantidad: {solicitud.cantidad or 'N/A'}\n\n"
            f"Ingresa a FlowManager para registrar la entrega."
        )
        send_email_safe(u.email, f"[FlowManager] Solicitud #{solicitud.id} aprobada para entrega", cuerpo_almacen)

    flash("Solicitud aprobada. Se ha notificado a solicitante y almacén (demo).", "success")
    return redirect(url_for("request_detail", request_id=request_id))


@app.route("/requests/<int:request_id>/reject", methods=["POST"])
@login_required
@role_required("aprobador", "admin")
def reject_request(request_id):
    solicitud = Request.query.get_or_404(request_id)
    if solicitud.estado != "PENDIENTE":
        flash("Solo se pueden rechazar solicitudes pendientes.", "warning")
        return redirect(url_for("request_detail", request_id=request_id))

    solicitud.estado = "RECHAZADA"
    db.session.commit()

    # Notificar a solicitante
    cuerpo = (
        f"Hola {solicitud.solicitante.nombre},\n\n"
        f"Tu solicitud #{solicitud.id} ha sido RECHAZADA.\n\n"
        f"Título: {solicitud.titulo}\n"
        f"Área: {solicitud.area.nombre}\n\n"
        f"Ingresa a FlowManager para ver detalles."
    )
    send_email_safe(solicitud.solicitante.email, f"[FlowManager] Solicitud #{solicitud.id} rechazada", cuerpo)

    flash("Solicitud rechazada. Se ha notificado al solicitante (demo).", "info")
    return redirect(url_for("request_detail", request_id=request_id))


@app.route("/requests/<int:request_id>/deliver", methods=["POST"])
@login_required
@role_required("almacen", "admin")
def deliver_request(request_id):
    solicitud = Request.query.get_or_404(request_id)
    if solicitud.estado != "APROBADA":
        flash("Solo se pueden entregar solicitudes aprobadas.", "warning")
        return redirect(url_for("request_detail", request_id=request_id))

    solicitud.estado = "ENTREGADA"
    db.session.commit()

    # Notificar a solicitante
    cuerpo = (
        f"Hola {solicitud.solicitante.nombre},\n\n"
        f"Tu solicitud #{solicitud.id} ha sido marcada como ENTREGADA.\n\n"
        f"Título: {solicitud.titulo}\n"
        f"Material: {solicitud.material or 'N/A'}\n"
        f"Cantidad: {solicitud.cantidad or 'N/A'}\n\n"
        f"Gracias por usar FlowManager."
    )
    send_email_safe(solicitud.solicitante.email, f"[FlowManager] Solicitud #{solicitud.id} entregada", cuerpo)

    flash("Entrega registrada. El flujo se ha completado.", "success")
    return redirect(url_for("request_detail", request_id=request_id))


# =========================
# Admin simple
# =========================

@app.route("/admin/users")
@login_required
@role_required("admin")
def admin_users():
    users = User.query.all()
    return render_template("admin_users.html", users=users, user=get_current_user())


@app.route("/admin/areas")
@login_required
@role_required("admin")
def admin_areas():
    areas = Area.query.all()
    return render_template("admin_areas.html", areas=areas, user=get_current_user())


@app.route("/admin/flows")
@login_required
@role_required("admin")
def admin_flows():
    flows = FlowType.query.all()
    return render_template("admin_flows.html", flows=flows, user=get_current_user())


# =========================
# Inicialización
# =========================

def init_db():
    db.create_all()
    seed_data()


if __name__ == "__main__":
    # En Flask 3 inicializamos explícitamente la BD aquí
    with app.app_context():
        init_db()
    app.run(debug=True)
