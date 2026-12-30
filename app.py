import os
import socket

import redis
from flask import Flask, jsonify, render_template_string
from redis.backoff import NoBackoff
from redis.retry import Retry

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }}</title>
  <style>
    body { font-family: system-ui, sans-serif; text-align: center; padding: 15vh 1rem;
           background: #10243e; color: #f4f7fb; }
    .count { font-size: 6rem; font-weight: 700; margin: 1rem 0; }
    .pod { color: #a9bdd6; }
  </style>
</head>
<body>
  <h1>{{ title }}</h1>
  <p class="count">{{ visits }}</p>
  <p class="pod">Brought to you by jenkins, Triggered on git push by webhook and served by {{ pod }}</p>
</body>
</html>"""


def create_app(store=None):
    app = Flask(__name__)
    title = os.environ.get("PAGE_TITLE", "Visitor counter")
    pod = socket.gethostname()  # In Kubernetes this is the pod name.

    if store is None:
        store = redis.Redis(
            host=os.environ.get("REDIS_HOST", "localhost"),
            socket_connect_timeout=1,
            socket_timeout=1,
            # Fail at once if Redis is down. Retries would keep the workers busy
            # and make /healthz too slow to answer.
            retry=Retry(NoBackoff(), 0),
        )

    @app.get("/")
    def home():
        return render_template_string(
            PAGE, title=title, visits=store.incr("visits"), pod=pod
        )

    @app.get("/api")
    def api():
        return jsonify(visits=store.incr("visits"), pod=pod)

    @app.get("/healthz")
    def healthz():
        """Is the app itself alive? Does not check Redis on purpose."""
        return "ok"

    @app.get("/readyz")
    def readyz():
        """Can the app serve visitors? Needs Redis."""
        store.ping()
        return "ready"

    @app.errorhandler(redis.RedisError)
    def redis_down(error):
        app.logger.error("Redis error: %s", error)
        return "Cannot reach Redis", 503

    return app
