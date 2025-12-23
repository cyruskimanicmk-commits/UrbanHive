web: PYTHONPATH=modules/website:modules/rems:modules/afms:integration-layer/service daphne -b 0.0.0.0 -p 8000 marketing_site.asgi:application
worker: PYTHONPATH=modules/website:modules/rems:modules/afms:integration-layer/service celery -A marketing_site worker --loglevel=info
beat: PYTHONPATH=modules/website:modules/rems:modules/afms:integration-layer/service celery -A marketing_site beat --loglevel=info
