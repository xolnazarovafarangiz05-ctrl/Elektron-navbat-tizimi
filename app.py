import os
from datetime import datetime
import requests
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///navbat.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# 3-bosqich uchun: agar TICKET_SERVICE_URL berilsa, alohida mikroservisga murojaat qiladi
TICKET_SERVICE_URL = os.environ.get("TICKET_SERVICE_URL", "").strip()

db = SQLAlchemy(app)


class ServiceType(db.Model):
    __tablename__ = "service_types"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)   # Masalan: A, B, C
    name = db.Column(db.String(120), nullable=False)               # Masalan: Kassa, Maslahat
    avg_minutes = db.Column(db.Integer, default=5, nullable=False)
    tickets = db.relationship("QueueTicket", backref="service_type", lazy=True)


class Client(db.Model):
    __tablename__ = "clients"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    tickets = db.relationship("QueueTicket", backref="client", lazy=True)


class QueueTicket(db.Model):
    __tablename__ = "queue_tickets"
    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(20), unique=True, nullable=False)  # Masalan: A-001
    status = db.Column(db.String(20), default="Kutilmoqda", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    service_type_id = db.Column(
        db.Integer, db.ForeignKey("service_types.id"), nullable=False
    )


def generate_ticket_number(service_code: str, current_count: int) -> str:
    """Monolit ichidagi standart raqam generatori."""
    if TICKET_SERVICE_URL:
        resp = requests.post(
            f"{TICKET_SERVICE_URL.rstrip('/')}/api/generate-ticket",
            json={"service_code": service_code, "sequence": current_count + 1},
            timeout=5,
        )
        resp.raise_for_status()
        return resp.json()["ticket_number"]
    return f"{service_code.upper()}-{current_count + 1:03d}"


def seed_initial_data():
    if ServiceType.query.count() == 0:
        db.session.add_all(
            [
                ServiceType(code="A", name="Xizmat ko'rsatish oynasi", avg_minutes=5),
                ServiceType(code="B", name="Mutaxassis konsultatsiyasi", avg_minutes=10),
                ServiceType(code="C", name="Hujjatlarni rasmiylashtirish", avg_minutes=8),
            ]
        )
        db.session.commit()


with app.app_context():
    db.create_all()
    seed_initial_data()


@app.route("/", methods=["GET"])
def index():
    q = request.args.get("q", "").strip()
    services = ServiceType.query.order_by(ServiceType.code).all()

    query = QueueTicket.query.join(Client).join(ServiceType)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            db.or_(
                QueueTicket.ticket_number.ilike(like_q),
                Client.full_name.ilike(like_q),
                Client.phone.ilike(like_q),
                ServiceType.name.ilike(like_q),
            )
        )

    tickets = query.order_by(QueueTicket.id.desc()).all()
    return render_template("index.html", services=services, tickets=tickets, q=q)


@app.route("/tickets/create", methods=["POST"])
def create_ticket():
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    service_id = request.form.get("service_type_id", type=int)

    if not full_name or not phone or not service_id:
        flash("Ism-sharif, telefon va xizmat turini to'ldiring.", "error")
        return redirect(url_for("index"))

    service = ServiceType.query.get_or_404(service_id)
    client = Client(full_name=full_name, phone=phone)
    db.session.add(client)
    db.session.flush()

    existing_count = QueueTicket.query.filter_by(service_type_id=service.id).count()
    ticket_num = generate_ticket_number(service.code, existing_count)

    ticket = QueueTicket(
        ticket_number=ticket_num,
        status="Kutilmoqda",
        client_id=client.id,
        service_type_id=service.id,
    )
    db.session.add(ticket)
    db.session.commit()
    flash(f"Navbat raqami yaratildi: {ticket_num}", "success")
    return redirect(url_for("index"))


@app.route("/tickets/<int:ticket_id>/status", methods=["POST"])
def update_status(ticket_id):
    ticket = QueueTicket.query.get_or_404(ticket_id)
    new_status = request.form.get("status", "").strip()
    allowed = ["Kutilmoqda", "Chaqirilmoqda", "Yakunlandi"]
    if new_status in allowed:
        ticket.status = new_status
        db.session.commit()
        flash(f"{ticket.ticket_number} holati '{new_status}' ga o'zgartirildi.", "success")
    return redirect(url_for("index"))


@app.route("/tickets/<int:ticket_id>/delete", methods=["POST"])
def delete_ticket(ticket_id):
    ticket = QueueTicket.query.get_or_404(ticket_id)
    num = ticket.ticket_number
    db.session.delete(ticket)
    db.session.commit()
    flash(f"{num} navbati o'chirildi.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
