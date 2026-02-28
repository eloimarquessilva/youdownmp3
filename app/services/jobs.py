import json
import re
import secrets
import shutil
import threading
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError


YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


class JobNotFoundError(Exception):
    pass


class JobStateError(Exception):
    pass


def utc_now() -> datetime:
    return datetime.now(UTC)


def is_supported_youtube_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
    except ValueError:
        return False

    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() in YOUTUBE_HOSTS


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:80] or "download"


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def extract_video_id(value: str) -> str | None:
    parsed = urlparse(value)
    host = parsed.netloc.lower()

    if host in {"youtu.be", "www.youtu.be"}:
        return parsed.path.lstrip("/").split("/")[0] or None

    query = parse_qs(parsed.query)
    return query.get("v", [None])[0]


def extract_playlist_id(value: str) -> str | None:
    parsed = urlparse(value)
    query = parse_qs(parsed.query)
    return query.get("list", [None])[0]


def is_video_url(value: str) -> bool:
    return extract_video_id(value) is not None


def canonical_video_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def canonical_playlist_url(playlist_id: str) -> str:
    return f"https://www.youtube.com/playlist?list={playlist_id}"


def build_target_url(entry: dict[str, Any]) -> str | None:
    webpage_url = entry.get("webpage_url") or entry.get("url")
    if not webpage_url:
        return None

    if isinstance(webpage_url, str) and webpage_url.startswith("http"):
        return webpage_url

    if isinstance(webpage_url, str) and re.fullmatch(r"[\w-]{11}", webpage_url):
        return canonical_video_url(webpage_url)

    return None


@dataclass
class Job:
    id: str
    url: str
    status: str
    message: str
    created_at: str
    updated_at: str
    completed_at: str | None = None
    total_items: int = 0
    processed_items: int = 0
    files: list[str] = field(default_factory=list)
    title: str = ""
    slug: str = "download"
    failed_items: int = 0
    error: str | None = None

    def to_public_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["download_url"] = f"/jobs/{self.id}/download" if self.status == "completed" else None
        return data


class JobRegistry:
    def __init__(
        self,
        storage_root: Path,
        max_concurrent_jobs: int,
        max_playlist_items: int,
        mp3_quality: str,
    ) -> None:
        self.storage_root = storage_root
        self.max_playlist_items = max_playlist_items
        self.mp3_quality = mp3_quality
        self._jobs: dict[str, Job] = {}
        self._lock = threading.RLock()
        self._semaphore = threading.Semaphore(max_concurrent_jobs)

    def create_job(self, url: str) -> Job:
        job_id = secrets.token_urlsafe(8)
        created = utc_now().isoformat()
        job = Job(
            id=job_id,
            url=url,
            status="queued",
            message="Job criado e aguardando processamento.",
            created_at=created,
            updated_at=created,
        )

        self._ensure_job_dirs(job_id)

        with self._lock:
            self._jobs[job_id] = job
            self._write_meta(job)

        worker = threading.Thread(
            target=self._run_job,
            args=(job_id,),
            daemon=True,
            name=f"job-{job_id}",
        )
        worker.start()
        return job

    def get(self, job_id: str) -> Job:
        with self._lock:
            job = self._jobs.get(job_id)

        if job:
            return job

        meta_path = self._meta_path(job_id)
        if not meta_path.exists():
            raise JobNotFoundError(job_id)

        job = Job(**json.loads(meta_path.read_text(encoding="utf-8")))
        with self._lock:
            self._jobs[job_id] = job
        return job

    def get_archive_path(self, job_id: str) -> Path:
        job = self.get(job_id)
        if job.status != "completed":
            raise JobStateError("O arquivo ainda nao esta pronto para download.")

        archive_path = self._job_path(job_id) / "result.zip"
        if not archive_path.exists():
            raise JobStateError("O arquivo zip nao foi encontrado.")
        return archive_path

    def cleanup_expired(self, ttl_minutes: int) -> None:
        cutoff = utc_now() - timedelta(minutes=ttl_minutes)
        for job_dir in self.storage_root.iterdir():
            if not job_dir.is_dir():
                continue

            meta_path = job_dir / "meta.json"
            if not meta_path.exists():
                shutil.rmtree(job_dir, ignore_errors=True)
                continue

            try:
                payload = json.loads(meta_path.read_text(encoding="utf-8"))
                updated_at = datetime.fromisoformat(payload["updated_at"])
            except (KeyError, ValueError, json.JSONDecodeError):
                shutil.rmtree(job_dir, ignore_errors=True)
                continue

            if updated_at < cutoff:
                shutil.rmtree(job_dir, ignore_errors=True)
                with self._lock:
                    self._jobs.pop(job_dir.name, None)

    def _run_job(self, job_id: str) -> None:
        with self._semaphore:
            try:
                self._process_job(job_id)
            except Exception as exc:  # pragma: no cover
                self._update_job(
                    job_id,
                    status="failed",
                    message="Falha inesperada durante o processamento.",
                    error=strip_ansi(str(exc)),
                )

    def _process_job(self, job_id: str) -> None:
        job = self.get(job_id)
        mp3_dir = self._job_path(job_id) / "mp3"

        self._update_job(
            job_id,
            status="processing",
            message="Lendo informacoes do video ou playlist.",
        )

        try:
            targets, title, slug = self._resolve_targets(job.url)
        except DownloadError as exc:
            self._update_job(
                job_id,
                status="failed",
                message="Nao foi possivel acessar a URL informada.",
                error=strip_ansi(str(exc)),
            )
            return

        total_items = len(targets)
        if total_items == 0:
            self._update_job(
                job_id,
                status="failed",
                message="Nenhum video valido foi encontrado na URL informada.",
                error="empty_target_list",
            )
            return

        if total_items > self.max_playlist_items:
            self._update_job(
                job_id,
                status="failed",
                message=f"A playlist excede o limite de {self.max_playlist_items} itens.",
                error="playlist_limit",
                total_items=total_items,
                title=title or "Playlist",
                slug=slug,
            )
            return

        self._update_job(
            job_id,
            status="processing",
            message="Baixando e convertendo para MP3.",
            total_items=total_items,
            title=title or "YouTube download",
            slug=slug,
        )

        attempted_items = 0
        failures: list[str] = []

        for index, target in enumerate(targets, start=1):
            item_title = target["title"]
            self._update_job(
                job_id,
                message=f"Baixando item {index} de {total_items}: {item_title}.",
                processed_items=attempted_items,
                failed_items=len(failures),
            )

            before_files = {path.name for path in mp3_dir.glob("*.mp3")}

            try:
                self._download_single_target(target["url"], mp3_dir)
            except DownloadError as exc:
                attempted_items += 1
                failures.append(f"{item_title}: {strip_ansi(str(exc))}")
                self._update_job(
                    job_id,
                    message=f"Ignorando item {index} de {total_items} por falha de acesso ou conversao.",
                    processed_items=attempted_items,
                    failed_items=len(failures),
                    error="\n".join(failures[:10]),
                )
                continue

            after_files = {path.name for path in mp3_dir.glob("*.mp3")}
            attempted_items += 1

            if after_files == before_files:
                failures.append(f"{item_title}: nenhum arquivo MP3 foi gerado")
                self._update_job(
                    job_id,
                    message=f"Ignorando item {index} de {total_items} porque nenhum MP3 foi gerado.",
                    processed_items=attempted_items,
                    failed_items=len(failures),
                    error="\n".join(failures[:10]),
                )
                continue

            self._update_job(
                job_id,
                message=f"Item {index} de {total_items} concluido.",
                processed_items=attempted_items,
                failed_items=len(failures),
            )

        mp3_files = sorted(mp3_dir.glob("*.mp3"))
        if not mp3_files:
            self._update_job(
                job_id,
                status="failed",
                message="Nenhum item da lista gerou MP3.",
                error="\n".join(failures[:10]) if failures else "empty_output",
                processed_items=attempted_items,
                failed_items=len(failures),
            )
            return

        self._update_job(
            job_id,
            message="Compactando arquivos em ZIP.",
            processed_items=attempted_items,
            failed_items=len(failures),
        )

        archive_path = self._job_path(job_id) / "result.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for mp3_file in mp3_files:
                archive.write(mp3_file, arcname=mp3_file.name)

        self._update_job(
            job_id,
            status="completed",
            message=self._completion_message(len(mp3_files), len(failures)),
            completed_at=utc_now().isoformat(),
            files=[path.name for path in mp3_files],
            processed_items=attempted_items,
            total_items=total_items,
            failed_items=len(failures),
            error="\n".join(failures[:10]) if failures else None,
        )

    def _resolve_targets(self, raw_url: str) -> tuple[list[dict[str, str]], str, str]:
        if is_video_url(raw_url):
            return self._resolve_single_video(raw_url)

        playlist_id = extract_playlist_id(raw_url)
        if playlist_id:
            return self._resolve_playlist(playlist_id)

        raise DownloadError("Nenhum video ou playlist valido foi encontrado.")

    def _resolve_single_video(self, raw_url: str) -> tuple[list[dict[str, str]], str, str]:
        video_id = extract_video_id(raw_url)
        if not video_id:
            raise DownloadError("URL de video invalida.")

        video_url = canonical_video_url(video_id)
        with YoutubeDL(self._ydl_options(noplaylist=True)) as ydl:
            info = ydl.extract_info(video_url, download=False)

        title = info.get("title") if isinstance(info, dict) else ""
        item_title = title or "Video do YouTube"
        return [{"url": video_url, "title": item_title}], item_title, slugify(item_title)

    def _resolve_playlist(self, playlist_id: str) -> tuple[list[dict[str, str]], str, str]:
        playlist_url = canonical_playlist_url(playlist_id)
        opts = self._ydl_options(noplaylist=False)
        opts["extract_flat"] = True
        opts["ignoreerrors"] = True

        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(playlist_url, download=False)

        if not isinstance(info, dict):
            raise DownloadError("Nao foi possivel ler a playlist.")

        title = info.get("title") or "Playlist do YouTube"
        entries = info.get("entries") or []
        targets: list[dict[str, str]] = []
        seen_urls: set[str] = set()

        for index, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict):
                continue

            target_url = build_target_url(entry)
            if not target_url or target_url in seen_urls:
                continue

            item_title = entry.get("title") or f"Item {index}"
            seen_urls.add(target_url)
            targets.append({"url": target_url, "title": item_title})

        return targets, title, slugify(title)

    def _download_single_target(self, url: str, mp3_dir: Path) -> None:
        download_opts = {
            **self._ydl_options(noplaylist=True),
            "format": "bestaudio/best",
            "outtmpl": str(mp3_dir / "%(title).150B [%(id)s].%(ext)s"),
            "restrictfilenames": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": self.mp3_quality,
                }
            ],
        }

        with YoutubeDL(download_opts) as ydl:
            ydl.download([url])

    def _ydl_options(self, noplaylist: bool) -> dict[str, Any]:
        return {
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "ignoreerrors": False,
            "noplaylist": noplaylist,
        }

    def _completion_message(self, success_count: int, failure_count: int) -> str:
        if failure_count:
            return (
                f"Arquivos prontos para download. {success_count} item(ns) com sucesso "
                f"e {failure_count} ignorado(s)."
            )
        return "Arquivos prontos para download."

    def _update_job(self, job_id: str, **changes: Any) -> None:
        with self._lock:
            job = self.get(job_id)
            for key, value in changes.items():
                setattr(job, key, value)
            job.updated_at = utc_now().isoformat()
            self._write_meta(job)

    def _write_meta(self, job: Job) -> None:
        meta_path = self._meta_path(job.id)
        meta_path.write_text(
            json.dumps(asdict(job), ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    def _ensure_job_dirs(self, job_id: str) -> None:
        job_path = self._job_path(job_id)
        (job_path / "mp3").mkdir(parents=True, exist_ok=True)

    def _job_path(self, job_id: str) -> Path:
        return self.storage_root / job_id

    def _meta_path(self, job_id: str) -> Path:
        return self._job_path(job_id) / "meta.json"
