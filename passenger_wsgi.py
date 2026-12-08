"""
cPanel "Setup Python App" entry point.
Application startup file: passenger_wsgi.py   Entry point: application
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fincalc_v2.settings.production")

from fincalc_v2.wsgi import application  # noqa: E402,F401
