"""Recursos públicos PWA; no accede a datos escolares ni a sesiones."""
from flask import Blueprint, current_app, make_response, render_template, send_from_directory

pwa_bp = Blueprint("pwa", __name__)


@pwa_bp.get("/manifest.webmanifest")
def manifest():
    response = send_from_directory(
        current_app.static_folder, "pwa/manifest.webmanifest",
        mimetype="application/manifest+json",
    )
    response.headers["Cache-Control"] = "no-cache, max-age=0"
    return response


@pwa_bp.get("/sw.js")
def service_worker():
    # Debe estar en la raíz del dominio para controlar todas las pantallas.
    response = send_from_directory(
        current_app.static_folder, "pwa/sw.js", mimetype="text/javascript",
    )
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


@pwa_bp.get("/instalar")
def instalar():
    return render_template("pwa/install.html")
