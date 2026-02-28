from pathlib import Path

from flask import Flask

from .config import Config
from .routes import bp
from .services.cleanup import start_cleanup_worker
from .services.jobs import JobRegistry


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(Config())

    storage_root = Path(app.config["STORAGE_ROOT"])
    storage_root.mkdir(parents=True, exist_ok=True)

    app.extensions["jobs"] = JobRegistry(
        storage_root=storage_root,
        max_concurrent_jobs=app.config["MAX_CONCURRENT_JOBS"],
        max_playlist_items=app.config["MAX_PLAYLIST_ITEMS"],
        mp3_quality=app.config["MP3_QUALITY"],
    )

    app.register_blueprint(bp)
    start_cleanup_worker(app)
    return app

