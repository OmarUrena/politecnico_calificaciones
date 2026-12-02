"""PWA sin almacenamiento de datos privados: instalación móvil y seguridad."""
import json
import re
import struct


def test_manifest_instalable_y_iconos(client):
    response = client.get("/manifest.webmanifest")
    assert response.status_code == 200
    assert response.mimetype == "application/manifest+json"
    data = json.loads(response.get_data(as_text=True))
    assert data["name"].startswith("Calificaciones")
    assert data["start_url"] == "/"
    assert data["scope"] == "/"
    assert data["display"] == "standalone"
    assert data["lang"] == "es-DO"
    assert {item["sizes"] for item in data["icons"]} == {"192x192", "512x512"}
    assert any("maskable" in item["purpose"] for item in data["icons"])
    for icon in data["icons"]:
        result = client.get(icon["src"])
        assert result.status_code == 200
        png = result.data
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", png[16:24])
        assert f"{width}x{height}" == icon["sizes"]


def test_service_worker_raiz_y_caché_publico(client):
    response = client.get("/sw.js")
    assert response.status_code == 200
    assert "javascript" in response.mimetype
    assert response.headers["Service-Worker-Allowed"] == "/"
    assert "no-store" in response.headers["Cache-Control"]
    worker = response.get_data(as_text=True)
    assert 'req.method !== "GET"' in worker
    assert 'req.mode === "navigate"' in worker
    assert "fetch(req).catch" in worker
    assert 'PUBLIC_PATHS.has(url.pathname)' in worker
    assert "cache.put(" not in worker
    assert "/student/" not in worker
    assert "/admin/" not in worker


def test_pantalla_instalación_publica(client):
    page = client.get("/instalar")
    html = page.get_data(as_text=True)
    assert page.status_code == 200
    assert "Android" in html and "iPhone" in html
    assert "Añadir a pantalla de inicio" in html
    assert 'id="pwa-install-now"' in html
    assert "Politécnico Profesor Plinio Martínez" in html
    assert "Internet" in html
    assert "no-store" in page.headers["Cache-Control"]


def test_base_incluye_pwa_en_login_y_no_rompe_login(client):
    response = client.get("/auth/login")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'rel="manifest"' in html
    assert "/manifest.webmanifest" in html
    assert "/static/pwa/install.js" in html
    assert "/instalar" in html
    assert 'viewport-fit=cover' in html
    assert 'name="csrf_token"' in html
    assert "no-store" in response.headers["Cache-Control"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_estudiante_no_almacena_calificaciones_en_caché(client):
    page = client.get("/auth/login")
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"',
                      page.get_data(as_text=True))
    assert match
    signed = client.post("/auth/login", data={
        "csrf_token": match.group(1),
        "username": "student",
        "password": "Prueba12345!",
    }, follow_redirects=True)
    assert signed.status_code == 200
    result = client.get("/student/mis-calificaciones")
    assert result.status_code == 200
    assert "Mis calificaciones" in result.get_data(as_text=True)
    assert "no-store" in result.headers["Cache-Control"]
    assert "no-cache" in result.headers["Pragma"]


def test_código_instalación_sin_deps_ni_fuga(client):
    js = client.get("/static/pwa/install.js")
    assert js.status_code == 200
    code = js.get_data(as_text=True)
    assert 'navigator.serviceWorker.register("/sw.js"' in code
    assert "beforeinstallprompt" in code
    assert "window.isSecureContext" in code
    offline = client.get("/static/pwa/offline.html")
    assert offline.status_code == 200
    assert "Sin conexión" in offline.get_data(as_text=True)
    assert "Las notas no se guardan" in offline.get_data(as_text=True)
