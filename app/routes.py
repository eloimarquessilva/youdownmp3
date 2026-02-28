from flask import Blueprint, current_app, jsonify, render_template, request, send_file

from .services.jobs import JobNotFoundError, JobStateError, is_supported_youtube_url


bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/__laragon_index__")
def laragon_index():
    return render_template("index.html")


@bp.get("/health")
def health():
    return {"status": "ok"}


@bp.post("/jobs")
def create_job():
    payload = request.get_json(silent=True) or request.form
    url = (payload.get("url") or "").strip()

    if not url:
        return jsonify({"error": "Informe uma URL do YouTube."}), 400

    if not is_supported_youtube_url(url):
        return jsonify({"error": "A URL deve ser do YouTube ou youtu.be."}), 400

    registry = current_app.extensions["jobs"]
    job = registry.create_job(url)
    return jsonify(job.to_public_dict()), 202


@bp.get("/jobs/<job_id>/status")
def job_status(job_id: str):
    registry = current_app.extensions["jobs"]

    try:
        job = registry.get(job_id)
    except JobNotFoundError:
        return jsonify({"error": "Job nao encontrado."}), 404

    return jsonify(job.to_public_dict())


@bp.get("/jobs/<job_id>/download")
def job_download(job_id: str):
    registry = current_app.extensions["jobs"]

    try:
        job = registry.get(job_id)
        archive_path = registry.get_archive_path(job_id)
    except JobNotFoundError:
        return jsonify({"error": "Job nao encontrado."}), 404
    except JobStateError as exc:
        return jsonify({"error": str(exc)}), 409

    return send_file(
        archive_path,
        as_attachment=True,
        download_name=f"{job.slug}.zip",
        mimetype="application/zip",
    )
