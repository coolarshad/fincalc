# Deploying on cPanel (no terminal needed)

Your content (database, uploads, secret key) lives in `~/fincalc_data`,
**outside** the repo. You can delete and re-clone the repo safely.

## First install

1. **Clone** the repo with *cPanel → Git Version Control*: clone URL
   `https://github.com/coolarshad/fincalc.git`, repository path `fincalc`
   (not the suggested `repositories/fincalc`). Or in Terminal:
   `git clone https://github.com/coolarshad/fincalc.git ~/fincalc && chmod 755 ~/fincalc`
2. **Create the app** in *cPanel → Setup Python App → Create Application*:

   | Field | Value |
   |---|---|
   | Python version | 3.13 (any 3.12+) |
   | Application root | `fincalc` |
   | Application URL | `financetoolslab.com` (leave the path empty) |
   | Application startup file | `fincalc_v2/wsgi.py` |
   | Application Entry point | `application` |

   Click **Create**. cPanel writes the Passenger block into `public_html/.htaccess`.
   Do not replace that file with anything else.
   cPanel also creates `passenger_wsgi.py`, `public/` and `tmp/` in the app
   folder; leave them (they are not in git). If cPanel ever overwrites
   `fincalc_v2/wsgi.py` with its own template, step 5 (`setup_site.py`)
   restores the correct file.
3. **Environment variables** (same page), then **Save**:
   - `ADMIN_PASSWORD`: a new password (12+ characters) for the `admin` login.
     Remove it after the first setup.
4. **Install packages**: under *Configuration files* add `requirements.txt`,
   then click **Run Pip Install → requirements.txt**.
5. **Set up the site**: in *Execute python script* enter `setup_site.py`
   and click **Run Script**. It should end with `Live pages: 30` and
   `Site address: https://financetoolslab.com`.
6. Click **Stop App**, then **Start App**. (On first install a plain *Restart*
   is not enough: LiteSpeed keeps showing its grey 404 until the app is
   stopped and started.)
7. *cPanel → Domains*: turn on **Force HTTPS Redirect** for the domain.
8. Remove the `ADMIN_PASSWORD` variable and **Save**.

## Updating after a `git pull`

1. *Git Version Control → Manage → Pull or Deploy → Update from Remote*,
   or in Terminal: `cd ~/fincalc && git pull`.
2. If `requirements.txt` changed: **Run Pip Install** again.
3. *Execute python script*: `setup_site.py`.
4. **Restart**.

## Checks if the site shows a 404 / error

- `https://financetoolslab.com/robots.txt` should show text starting `User-agent: *`.
- LiteSpeed's own grey "404 Not Found" page means the web server is not
  running the app: check `public_html/.htaccess` has the
  `CLOUDLINUX PASSENGER CONFIGURATION` block pointing to
  `/home/<user>/fincalc` and that `~/fincalc` is `chmod 755`, then
  **Stop App** and **Start App** (not just Restart).
- To test the app without the web server, in Terminal:
  `cd ~/fincalc && ~/virtualenv/fincalc/3.13/bin/python -c "import passenger_wsgi"`
  must finish with no error.
- Errors from the app are written to `stderr.log` in the application root.

## Backups

Download `~/fincalc_data/db.sqlite3` from File Manager now and then.
That one file holds every page and edit made in the Wagtail admin.
