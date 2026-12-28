# Manahil Mohamed — Portfolio

A Django portfolio and art gallery project. Phase 1 provides the database models,
Django admin, image processing and seed command. Phase 2 provides the public
Home, About, Experience, Hire Me and gallery list pages with the shared theme.
Phase 3 provides the Three.js gallery experience and artwork interest form.
Phase 4 provides the GSAP intro sequence, Replay Intro control and session replay tracking.

## Requirements

- Python 3.12 or newer
- Windows, macOS or Linux

## Setup on Windows (PowerShell)

Open PowerShell in this folder and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

If PowerShell blocks virtual-environment activation, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that PowerShell
window, then activate again. The development admin is at
<http://127.0.0.1:8000/admin/>.

To use Command Prompt instead, create/activate the environment with
`py -3.12 -m venv .venv` and `.venv\Scripts\activate`, then use
`copy .env.example .env` before following the remaining commands.

The `seed` command is safe to run more than once. It only adds missing records
and files, so it does not replace content that has already been edited in admin.
Uploaded originals are kept in `media/`; optimized WebP copies are created
automatically for website display.

## Import artworks from CSV

Place the CSV in the project folder and its source images under `artwork/`.
Preview the changes before importing:

```powershell
python manage.py import_artworks artworks.csv --dry-run
```

After reviewing the report, omit `--dry-run` to import. Existing artwork is
matched by title or image filename, and populated admin fields are preserved by
default. Add `--overwrite` to replace populated fields with CSV values; blank
size, year and price values then clear those fields. Images are stored in
`media/`, with optimized WebP copies generated automatically.

## Setup on macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Visit <http://127.0.0.1:8000/admin/> after starting the server.

## Configuration

`.env` is local-only and excluded from Git. `DJANGO_DEBUG` and
`DJANGO_ALLOWED_HOSTS` configure the development server. Without a `.env` file,
settings default to local development (`DEBUG=True`) so `runserver` serves static
and uploaded media. SQLite is the default.
To use PostgreSQL, create the database and set `DB_ENGINE=postgresql`,
`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` in `.env`.
The pinned PostgreSQL driver is included in `requirements.txt`.

Email uses Django's console backend in development: sent messages appear in the
server console. Configure `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`,
`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and
`DEFAULT_FROM_EMAIL` for an SMTP provider.

### Backblaze B2 media storage

Set `USE_B2=True` in `.env` and configure `B2_KEY_ID`,
`B2_APPLICATION_KEY`, `B2_BUCKET_NAME`, `B2_ENDPOINT_URL`, and `B2_REGION`.
Use the S3-compatible endpoint and matching region from the Backblaze bucket
details. The bucket can remain private: media URLs are signed with temporary
read authorization. Configure the bucket's S3 CORS policy to allow `GET` and
`HEAD` from gallery origins. With `USE_B2=False`, uploaded files continue to use
local `media/`; static files remain on the existing Django static-files backend.

To copy existing local media while retaining the names already stored in the
database, preview first and then run:

```powershell
python manage.py copy_media_to_b2 --dry-run
python manage.py copy_media_to_b2
```

The command skips objects already in the bucket. For 3D gallery textures,
configure the bucket's S3 CORS policy to allow `GET` and `HEAD` from each site
origin that serves the gallery. The application does not change the bucket's
visibility.

Do not use the development secret key, debug setting, or static development
server as a production configuration.

## Production deployment

1. Explicitly set `DJANGO_DEBUG=False`, a long random `DJANGO_SECRET_KEY`, and the public
   domain in `DJANGO_ALLOWED_HOSTS`.
2. Add `https://your-domain.example` to `DJANGO_CSRF_TRUSTED_ORIGINS`.
3. Keep `DJANGO_SECURE_SSL_REDIRECT=True` and serve everything over HTTPS.
4. Use PostgreSQL by setting `DB_ENGINE=postgresql` and the database values.
5. Configure SMTP with `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`.
6. Run `python manage.py migrate`, `python manage.py collectstatic --noinput`,
   and `python manage.py createsuperuser`.

`media/` is not permanently stored on many app-hosting platforms. Attach a
persistent disk and set `MEDIA_ROOT` to a directory on that disk, then back up
that directory. The original image and optimized WebP copy must both persist.
For object storage, add a Django storage backend and point `MEDIA_URL` at the
object CDN URL. Static files should be collected and served from the host or a CDN.

## Supplied files

- The supplied `Brand/logo.svg` is available at `/static/brand/logo.svg`.
- Portfolio and artwork source images are in `artwork/`.
- Design references are in `reference/`.
