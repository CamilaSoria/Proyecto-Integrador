import os, re, sys, subprocess, collections

OUT = open("inventario.txt", "w", encoding="utf-8")
def p(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUT.write(s + "\n")
def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (r.stdout + r.stderr).strip()

p("== ENTORNO ==")
p(run(f'"{sys.executable}" --version'))
if os.path.exists("requirements.txt"):
    p(open("requirements.txt", encoding="utf-8", errors="replace").read())
else:
    p(run(f'"{sys.executable}" -m pip freeze'))

p("\n== LINEAS DE CODIGO ==")
skip = {".git", "venv", ".venv", "env", "node_modules", "__pycache__", "migrations", "staticfiles"}
cnt = collections.Counter(); files = collections.Counter(); tests = []
for root, dirs, fs in os.walk("."):
    dirs[:] = [d for d in dirs if d not in skip]
    for f in fs:
        ext = os.path.splitext(f)[1]
        if ext in (".py", ".html", ".css", ".js"):
            path = os.path.join(root, f)
            n = sum(1 for _ in open(path, encoding="utf-8", errors="replace"))
            cnt[ext] += n; files[ext] += 1
            if ext == ".py" and "test" in f.lower(): tests.append(path)
for k in cnt: p(k, files[k], "archivos", cnt[k], "lineas")
p("Archivos de pruebas:", tests)

p("\n== MODELOS ==")
try:
    m = re.search(r'DJANGO_SETTINGS_MODULE["\']\s*,\s*["\']([^"\']+)', open("manage.py").read())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", m.group(1))
    sys.path.insert(0, os.getcwd())
    import django; django.setup()
    from django.apps import apps
    from django.conf import settings
    p("BASE DE DATOS:", settings.DATABASES["default"]["ENGINE"])
    p("APPS:", [a for a in settings.INSTALLED_APPS if not a.startswith("django.")])
    p("MIDDLEWARE:", settings.MIDDLEWARE)
    for model in apps.get_models():
        if model._meta.app_label in ("admin", "auth", "contenttypes", "sessions"): continue
        campos = [f"{f.name}:{f.get_internal_type()}" + (f"->{f.related_model.__name__}" if f.is_relation and f.related_model else "") for f in model._meta.get_fields() if hasattr(f, "get_internal_type")]
        p(f"{model._meta.app_label}.{model.__name__}: " + ", ".join(campos))
    p("\n== RUTAS ==")
    from django.urls import get_resolver
    def walk(pats, pre=""):
        for u in pats:
            if hasattr(u, "url_patterns"): walk(u.url_patterns, pre + str(u.pattern))
            else: p(pre + str(u.pattern), "|", getattr(u, "name", ""))
    walk(get_resolver().url_patterns)
except Exception as e:
    p("ERROR django:", e)

p("\n== PRUEBAS ==")
p(run(f'"{sys.executable}" manage.py test -v 2'))

p("\n== GIT ==")
log = run('git log --reverse --date=short --pretty=format:"%ad | %s"').splitlines()
p("Commits:", len(log))
dias = collections.Counter(l.split(" | ")[0] for l in log)
p("Dias con actividad:", len(dias), "| primero:", log[0] if log else "-", "| ultimo:", log[-1] if log else "-")
p("Commits por fecha:", dict(dias))
p("Todos los mensajes:\n" + "\n".join(log))

OUT.close()
print("\nListo: se creo inventario.txt")