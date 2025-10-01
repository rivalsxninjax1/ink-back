Production Readiness Checklist

This document summarizes what’s configured for production and how to deploy safely.

Key Settings
- `ENVIRONMENT=production` selects hardened settings in `rms_backend/settings/production.py`.
- Secrets and hosts are env-driven via `.env` or environment variables.
- `DJANGO_SECRET_KEY` is required; `DEBUG` disabled; `ALLOWED_HOSTS` enforced.
- DRF defaults to JSON rendering and `IsAuthenticated` permissions; public endpoints explicitly relax permissions.
- Channels configured; Redis channels layer used when `REDIS_URL` is set.
- Static files served via WhiteNoise; you may serve static/media via Nginx too.

Prerequisites
- Database provisioned (Postgres recommended). Set `DATABASE_URL` or `PG_*` vars.
- Redis for caching + channels. Set `REDIS_URL`.
- Email settings configured (`EMAIL_HOST`, `EMAIL_HOST_USER`, etc.)
- Optional: Sentry DSN (`SENTRY_DSN`), JSON logs (`USE_JSON_LOGGING=1`).

Pre-deploy Commands
```
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check --deploy
```

Application Server (pick one)
- Gunicorn (WSGI): `gunicorn rms_backend.wsgi:application --bind 0.0.0.0:8000 --workers $(python -c 'import multiprocessing as m; print(m.cpu_count()*2+1)')`
- Daphne (ASGI): `daphne -b 0.0.0.0 -p 8000 -w $(python -c 'import multiprocessing as m; print(m.cpu_count()*2+1)') rms_backend.asgi:application`
- Gunicorn+UvicornWorker (ASGI): `gunicorn rms_backend.asgi:application -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --workers $(python -c 'import multiprocessing as m; print(m.cpu_count()*2+1)')`

Systemd & Nginx
- Templates in `deploy/systemd/*.service` and `deploy/nginx/rms_backend.conf`.
- Replace paths/domains; enable services; reload Nginx.

Logging & Monitoring
- Structured logging optional; systemd + Nginx logs.
- Health endpoint at `/health/` checks DB/cache/broker.

Security Notes
- HSTS + SSL redirects in production. Terminate TLS at Nginx.
- CORS restricted via `CORS_ALLOWED_ORIGINS`.
- Strong password/validators enabled.

