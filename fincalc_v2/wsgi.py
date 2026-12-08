"""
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
