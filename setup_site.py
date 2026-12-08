"""
One-step setup / update for cPanel (no terminal needed).

cPanel > Setup Python App > "Execute python script": setup_site.py

Safe to run after every clone or git pull. It:
  1. creates or updates the database (outside the repo, in ~/fincalc_data)
  2. creates the site content if the database is empty
  3. applies the latest SEO content (changes only pages that differ)
  4. collects static files and sets the site address
  5. sets the admin password from ADMIN_PASSWORD, if given

Optional environment variables (Setup Python App > Environment variables):
  ADMIN_PASSWORD   new password for the "admin" user (12+ characters)
  SITE_HOSTNAME    defaults to financetoolslab.com
  FINCALC_DATA_DIR where the database/media/secret key live (default ~/fincalc_data)
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

# Load Django directly (not via wsgi.py, which cPanel may overwrite)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fincalc_v2.settings.production")
import django  # noqa: E402
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402

db_path = settings.DATABASES["default"]["NAME"]
legacy_db = os.path.join(HERE, "db.sqlite3")
print("Database:", db_path)

# One-time move: adopt an older database that was kept inside the repo folder
if not os.path.exists(db_path) and os.path.exists(legacy_db) and os.path.getsize(legacy_db) > 0:
    shutil.copy2(legacy_db, db_path)
    print("Copied existing database from", legacy_db)

call_command("migrate", interactive=False, verbosity=0)
print("Migrations: up to date")

from calculators.models import CalculatorPage  # noqa: E402
from wagtail.models import Page, Site  # noqa: E402

if not CalculatorPage.objects.exists():
    print("Empty database: creating site content...")
    call_command("seed_data", verbosity=0)

call_command("apply_seo_content", verbosity=0)
call_command("collectstatic", interactive=False, verbosity=0)
print("Content and static files: up to date")

site = Site.objects.get(is_default_site=True)
site.hostname = os.environ.get("SITE_HOSTNAME", "financetoolslab.com")
site.port = 443
site.site_name = "FinanceToolsLab.com"
site.save()

admin = get_user_model().objects.filter(username="admin").first()
if admin:
    password = os.environ.get("ADMIN_PASSWORD", "")
    if password and len(password) < 12:
        print("ADMIN_PASSWORD ignored: use 12 or more characters")
    elif password:
        admin.set_password(password)
        admin.save()
        print("Admin password updated from ADMIN_PASSWORD (you can remove the variable now)")
    elif admin.check_password("admin123"):
        admin.set_unusable_password()
        admin.save()
        print("Old default admin password disabled: set ADMIN_PASSWORD and run again")
    elif not admin.has_usable_password():
        print("Admin has no password yet: set ADMIN_PASSWORD and run again")

# cPanel's "Create Application" can replace the startup file with a template
# that loads itself forever. Detect that and put the correct file back.
WSGI = os.path.join(HERE, "fincalc_v2", "wsgi.py")
GOOD_WSGI = '''"""
WSGI entry point. Also the cPanel "Setup Python App" startup file:
  Application startup file: fincalc_v2/wsgi.py   Entry point: application
"""
import os
import sys

# Passenger loads this file by path, so put the project root on sys.path.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fincalc_v2.settings.production")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
'''
current = open(WSGI).read() if os.path.exists(WSGI) else ""
if "get_wsgi_application" not in current:
    with open(WSGI, "w") as fh:
        fh.write(GOOD_WSGI)
    print("Fixed fincalc_v2/wsgi.py (cPanel had replaced it)")

print("Live pages:", Page.objects.live().count())
print("Site address:", site.root_url)
print("Done. Now click Restart in Setup Python App.")
