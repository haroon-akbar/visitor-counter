import os
import socket

import redis
from flask import Flask, jsonify, render_template, request
from redis.backoff import NoBackoff
from redis.retry import Retry


def create_app(store=None):
    app = Flask(__name__)
    title = os.environ.get("PAGE_TITLE", "Visitor counter")
    version = os.environ.get("APP_VERSION", "dev")  # Set when the image is built.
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
        return render_template(
            "index.html",
            title=title,
            visits=store.incr("visits"),
            pod=pod,
            version=version,
        )

    @app.get("/api")
    def api():
        return jsonify(visits=store.incr("visits"), pod=pod)

    @app.get("/api/pod")
    def pod_info():
        """Which pod answered? Does not change the count or need Redis."""
        return jsonify(pod=pod, version=version)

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
        if request.path == "/":  # People get a proper page, health checks get text.
            return render_template("unavailable.html", title=title), 503
        return "Cannot reach Redis", 503

    return app
