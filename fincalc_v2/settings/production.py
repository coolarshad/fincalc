import os
from .base import *

DEBUG = False

# Everything that must survive a re-clone lives outside the repo:
# database, uploaded media and the generated secret key.
DATA_DIR = os.getenv("FINCALC_DATA_DIR", os.path.join(os.path.expanduser("~"), "fincalc_data"))
os.makedirs(DATA_DIR, exist_ok=True)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DATABASE_PATH", os.path.join(DATA_DIR, "db.sqlite3")),
    }
}
MEDIA_ROOT = os.path.join(DATA_DIR, "media")


def _secret_key():
    """SECRET_KEY env var, else a random key generated once and kept in DATA_DIR."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = os.path.join(DATA_DIR, "secret_key.txt")
    if not os.path.exists(path):
        from django.core.management.utils import get_random_secret_key
        with open(path, "w") as fh:
            fh.write(get_random_secret_key())
        os.chmod(path, 0o600)
    with open(path) as fh:
        return fh.read().strip()


SECRET_KEY = _secret_key()

ALLOWED_HOSTS = [
    'financetoolslab.com',
    'www.financetoolslab.com',
    'financetoollab.com',
    'www.financetoollab.com',
    'localhost',
    '127.0.0.1',
]

# Allow overriding/extending ALLOWED_HOSTS from environment variable
env_hosts = os.getenv('ALLOWED_HOSTS')
if env_hosts:
    ALLOWED_HOSTS.extend([h.strip() for h in env_hosts.split(',') if h.strip()])

CSRF_TRUSTED_ORIGINS = [
    'https://financetoolslab.com',
    'https://www.financetoolslab.com',
    'https://financetoollab.com',
    'https://www.financetoollab.com',
    'http://localhost',
    'http://127.0.0.1',
]

WAGTAILADMIN_BASE_URL = 'https://financetoolslab.com'

# Redirect www./alias domains (and proxied http) here; see core.middleware
CANONICAL_HOST = os.getenv('CANONICAL_HOST', 'financetoolslab.com')

try:
    from .local import *
except ImportError:
    pass
