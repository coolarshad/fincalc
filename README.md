# FinanceToolsLab.com

Financial calculators built with Django + Wagtail, deployed on cPanel (Passenger).

## Layout

```
fincalc_v2/      Django project: settings/, urls.py, wsgi.py, 404/500 templates
core/            shared templates, static assets, SEO tags, management commands
calculators/     calculator pages, calculator-engine.js, tests
categories/      category pages
home/            home page
search/          search view
scripts/         run_engine.mjs (runs the JS engine in Node for tests/snapshots)
manage.py
passenger_wsgi.py   cPanel entry point
setup_site.py       one-step setup/update script for cPanel
DEPLOY.md           cPanel deployment guide
```

## Local development

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_data        # first run only, on an empty database
.venv/bin/python manage.py runserver
```

Tests (need Node.js for the calculator-engine checks):

```bash
.venv/bin/python manage.py test
```

## Deploying

See [DEPLOY.md](DEPLOY.md).
