"""
ASGI config for julia_english project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
import os.path

from django.core.asgi import get_asgi_application
from starlette.staticfiles import StaticFiles
from starlette.applications import Starlette
from starlette.routing import Mount

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'julia_english.settings')

django_asgi_app = get_asgi_application()

static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'staticfiles'))

if not os.path.exists(static_dir):
    raise RuntimeError(f"Static files directory does not exist: {static_dir}")

static_files = StaticFiles(directory=static_dir, html=True)

app = Starlette(routes=[
    Mount('/static', app=static_files),
    Mount('/', app=django_asgi_app),
])

application = app
