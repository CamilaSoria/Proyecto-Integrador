import os, re, sys, ast, subprocess, collections

OUT = open("inventario2.txt", "w", encoding="utf-8")
def p(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUT.write(s + "\n")
def run(cmd, t=300):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return f"ERROR: {e}"

SKIP = {".git", "venv", ".venv", "env", "node_modules", "__pycache__", "staticfiles", "migrations", "media"}
def files(exts):
    for root, dirs, fs in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in fs:
            if os.path.splitext(f)[1] in exts:
                yield os.path.join(root, f)

p("== CLASES Y FUNCIONES POR ARCHIVO ==")
for path in sorted(files({".py"})):
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
        tree = ast.parse(src)
    except Exception as e:
        p(path, "no se pudo leer:", e); continue
    names = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    p(f"{path} ({len(src.splitlines())} lineas): " + ", ".join(names))

p("\n== ARCHIVOS DE PRUEBAS ==")
for path in sorted(files({".py"})):
    if "test" in os.path.basename(path).lower():
        src = open(path, encoding="utf-8", errors="replace").read()
        p(path, "| def test_:", len(re.findall(r"def test_", src)), "| lineas:", len(src.splitlines()))
        if not re.search(r"def test_", src):
            p("   primeras lineas:", " // ".join(src.splitlines()[:12]))

p("\n== CORE_INTELLIGENCE ==")
base = os.path.join("apps", "core_intelligence")
for path in sorted(files({".py"})):
    if path.replace("\\", "/").startswith("./apps/core_intelligence") and not path.endswith("__init__.py"):
        p(f"--- {path} ---")
        p("\n".join(open(path, encoding="utf-8", errors="replace").read().splitlines()[:60]))

p("\n== BUSQUEDAS EN EL CODIGO ==")
KW = {
 "tfidf/coseno": r"tfidf|tf-idf|cosine|coseno|similitud",
 "hmac/firma": r"hmac|x-signature|compare_digest",
 "cupos/transacciones": r"select_for_update|transaction\.atomic|cupo_disponible",
 "control de acceso": r"login_required|user_passes_test|PermissionDenied|is_staff|UserPassesTest",
 "mapa": r"leaflet|mapbox|google\.maps|openstreetmap",
 "favoritos": r"favorit",
 "comparador": r"compar",
 "temporada": r"temporada",
 "cercania": r"haversine|cercan|geolocation",
 "correo": r"send_mail|EMAIL_BACKEND|EmailMessage",
 "bloqueo de cuenta": r"bloqueado_hasta|intentos_fallidos",
 "auditoria": r"Auditoria",
}
for k, rx in KW.items():
    p(f"\n-- {k} --")
    n = 0
    for path in sorted(files({".py", ".html", ".js"})):
        for i, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
            if re.search(rx, line, re.I):
                p(f"{path}:{i}: {line.strip()[:150]}"); n += 1
                if n >= 12: break
        if n >= 12: break
    if n == 0: p("(sin coincidencias)")

p("\n== PLANTILLAS Y JS ==")
p("HTML:", sorted(os.path.relpath(x) for x in files({".html"})))
p("JS:", sorted(os.path.relpath(x) for x in files({".js"})))

p("\n== AJUSTES Y DATOS ==")
try:
    m = re.search(r'DJANGO_SETTINGS_MODULE["\']\s*,\s*["\']([^"\']+)', open("manage.py").read())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", m.group(1))
    sys.path.insert(0, os.getcwd())
    import django; django.setup()
    from django.conf import settings
    from django.apps import apps
    for k in ("DEBUG", "LANGUAGE_CODE", "TIME_ZONE", "ALLOWED_HOSTS", "AUTH_USER_MODEL", "EMAIL_BACKEND", "LOGIN_URL"):
        p(k, "=", getattr(settings, k, "(no definido)"))
    for k in dir(settings):
        if any(w in k for w in ("WEBHOOK", "PAYMENT", "SECRET")):
            p(k, "= definido (valor oculto)")
    for model in apps.get_models():
        if model._meta.app_label in ("admin", "auth", "contenttypes", "sessions", "admin_interface"): continue
        try: p(f"filas {model._meta.label}:", model.objects.count())
        except Exception as e: p(f"filas {model._meta.label}: error", e)
except Exception as e:
    p("ERROR django:", e)

p("\n== EJECUCION DE PRUEBAS POR APP ==")
for label in ("apps.authentication", "apps.inventory", "apps.bookings", "apps.landing", "apps.core_intelligence", "apps.gestion", "tests"):
    p(f"\n--- manage.py test {label} ---")
    p(run(f'"{sys.executable}" manage.py test {label} -v 2')[-1800:])
p("\n--- pytest ---")
p(run(f'"{sys.executable}" -m pytest -q apps tests')[-1800:])
p("\n--- migraciones pendientes ---")
p(run(f'"{sys.executable}" manage.py makemigrations --check --dry-run')[-600:])

p("\n== GIT ==")
p(run("git status --short")[:1500])
p(run("git branch -a"))
p(run("git remote -v"))

OUT.close()
print("\nListo: se creo inventario2.txt")