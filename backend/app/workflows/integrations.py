"""SMTP facultatif et transport HTTPS à destinations explicitement autorisées."""

import http.client
import ipaddress
import json
import smtplib
import socket
import ssl
from email.message import EmailMessage
from urllib.parse import urlsplit

from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.db.models import Delivery


def check_url(url, *, resolve=True):
    """Valide l'URL et résout une destination publique pour prévenir le SSRF."""
    parsed = urlsplit(url)
    allowed = {host.strip().lower() for host in settings().webhook_allowlist.split(",") if host.strip()}
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.hostname.lower() not in allowed
        or parsed.username
        or parsed.password
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Webhook HTTPS sur un hôte explicitement autorisé requis")
    addresses = []
    if resolve:
        addresses = [row[4][0] for row in socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)]
        if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
            raise ValueError("Destination webhook privée, locale ou réservée")
    return parsed, addresses


def webhook(url, key, payload):
    """Appelle une adresse vérifiée avec TLS, sans redirection ni proxy."""
    parsed, addresses = check_url(url)
    context = ssl.create_default_context()
    connection = http.client.HTTPSConnection(parsed.hostname, timeout=8, context=context)
    # Épingle la résolution IP pour éviter un second DNS entre la vérification et la connexion.
    connection._create_connection = lambda _endpoint, timeout, source_address: socket.create_connection(
        (addresses[0], 443), timeout, source_address
    )
    try:
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        connection.request(
            "POST",
            target,
            body=json.dumps(payload),
            headers={"Content-Type": "application/json", "Idempotency-Key": key},
        )
        with connection.getresponse() as response:
            if not 200 <= response.status < 300:
                raise RuntimeError("Webhook: réponse HTTP hors 2xx")
    finally:
        connection.close()


def send_email(recipient, subject, body):
    """Envoie un message sans données documentaires par le relais configuré."""
    cfg = settings()
    if cfg.private_mode:
        raise ValueError("Les intégrations sont désactivées en mode privé")
    if not cfg.smtp_host or not cfg.smtp_from or not recipient:
        raise ValueError("Configurer SMTP_HOST, SMTP_FROM et REVIEW_EMAIL")
    if cfg.smtp_username and not cfg.smtp_starttls:
        raise ValueError("STARTTLS est requis pour authentifier le relais SMTP")
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = cfg.smtp_from, recipient, subject
    message.set_content(body)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10) as smtp:
        if cfg.smtp_starttls:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_default_certs()
            context.verify_mode = ssl.CERT_REQUIRED
            context.check_hostname = True
            smtp.starttls(context=context)
        if cfg.smtp_username:
            smtp.login(cfg.smtp_username, cfg.smtp_password)
        smtp.send_message(message)


def once(db, key, operation):
    """Réserve l'effet avant émission et évite une seconde émission ambiguë."""
    delivery = db.get(Delivery, key)
    if delivery:
        if delivery.status == "sent":
            return
        raise RuntimeError("Envoi réservé ou incertain : vérifier le destinataire avant nouvelle émission")
    try:
        db.add(Delivery(key=key, status="reserved"))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise RuntimeError("Envoi déjà réservé") from exc
    try:
        operation()
    except Exception:
        db.get(Delivery, key).status = "uncertain"
        db.commit()
        raise
    db.get(Delivery, key).status = "sent"
    db.commit()
