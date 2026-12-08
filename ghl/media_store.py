import os
import time
from datetime import datetime, timezone
from urllib.parse import urlparse
import requests

AUDIO_EXTENSIONS = {".mp3", ".ogg", ".oga", ".wav", ".wave", ".m4a", ".aac", ".webm", ".opus"}
MEDIA_LOG_FILE = "dados/erros_midia.log"


def _append_media_log(event: str, url: str, detail: str, log_file: str = MEDIA_LOG_FILE) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    line = f"[{ts}] [{event}] url={url} | {detail}\n"
    try:
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def extract_attachment_urls(attachments) -> list[str]:
    urls: list[str] = []
    if not attachments:
        return urls

    if isinstance(attachments, list):
        for item in attachments:
            if isinstance(item, str) and item.startswith("http"):
                urls.append(item)
            elif isinstance(item, dict):
                url = item.get("url") or item.get("downloadUrl") or item.get("src")
                if url and isinstance(url, str):
                    urls.append(url)
    elif isinstance(attachments, str) and attachments.startswith("http"):
        urls.append(attachments)

    return urls


def _resolve_audio_extension(url: str, content_type: str) -> str:
    ext = os.path.splitext(urlparse(url).path)[1].lower()
    if ext in AUDIO_EXTENSIONS:
        return ext
    ct = (content_type or "").lower()
    if "ogg" in ct:
        return ".ogg"
    if "wav" in ct or "wave" in ct:
        return ".wav"
    if "mp4" in ct or "m4a" in ct:
        return ".m4a"
    if "mpeg" in ct or "mp3" in ct:
        return ".mp3"
    return ""


def download_audio(
    url: str,
    base_name: str,
    output_dir: str,
    only_audio: bool = True,
    verbose_errors: bool = False,
    log_file: str = MEDIA_LOG_FILE,
) -> str | None:
    ext_from_url = os.path.splitext(urlparse(url).path)[1].lower()
    if only_audio and ext_from_url and ext_from_url not in AUDIO_EXTENSIONS:
        _append_media_log("IGNORADO_EXT", url, f"base_name={base_name} ext={ext_from_url}", log_file)
        return None

    delay = 1.0
    for attempt in range(1, 5):
        try:
            resp = requests.get(url, timeout=60)

            if resp.status_code == 404:
                _append_media_log(
                    "HTTP_404",
                    url,
                    f"base_name={base_name} status=404 not_found (sem retry)",
                    log_file,
                )
                if verbose_errors:
                    print(f"[Aviso][404] Midia nao encontrada ({base_name}): {url}", flush=True)
                return None

            if resp.status_code == 429 or resp.status_code >= 500:
                _append_media_log(
                    "HTTP_RETRY",
                    url,
                    f"base_name={base_name} status={resp.status_code} attempt={attempt}/4",
                    log_file,
                )
                if attempt == 4:
                    resp.raise_for_status()
                time.sleep(delay)
                delay = min(delay * 2, 20.0)
                continue

            resp.raise_for_status()

            content_type = (resp.headers.get("Content-Type") or "").lower()
            ext = _resolve_audio_extension(url, content_type)
            if only_audio:
                is_audio_ct = "audio/" in content_type or "ogg" in content_type
                if ext not in AUDIO_EXTENSIONS and not is_audio_ct:
                    _append_media_log(
                        "NAO_AUDIO",
                        url,
                        f"base_name={base_name} ext={ext} content_type={content_type}",
                        log_file,
                    )
                    return None
                if ext not in AUDIO_EXTENSIONS:
                    ext = ".ogg" if "ogg" in content_type else ".mp3"

            os.makedirs(output_dir, exist_ok=True)
            filepath = os.path.join(output_dir, f"{base_name}{ext}")
            if not os.path.exists(filepath):
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                _append_media_log(
                    "BAIXADO",
                    url,
                    f"base_name={base_name} file={filepath} bytes={len(resp.content)}",
                    log_file,
                )
            else:
                _append_media_log(
                    "JA_EXISTIA",
                    url,
                    f"base_name={base_name} file={filepath}",
                    log_file,
                )
            return filepath

        except Exception as exc:
            _append_media_log(
                "ERRO_REDE",
                url,
                f"base_name={base_name} attempt={attempt}/4 exc={type(exc).__name__}: {exc}",
                log_file,
            )
            if attempt == 4:
                if verbose_errors:
                    print(f"[Aviso] Falha ao baixar midia {url}: {exc}", flush=True)
                return None
            time.sleep(delay)
            delay = min(delay * 2, 20.0)

    return None


def classify_message(msg: dict, urls: list[str], local_files: list[str]) -> tuple[bool, bool, bool]:
    msg_type = str(msg.get("messageType") or "").upper()
    body = str(msg.get("body") or "").lower()

    is_system = "ACTIVITY" in msg_type or body in {
        "opportunity created",
        "opportunity updated",
        "opportunity status changed",
    }
    is_internal = "INTERNAL_COMMENT" in msg_type

    has_audio = bool(local_files)
    if not has_audio and urls:
        for u in urls:
            if os.path.splitext(urlparse(u).path)[1].lower() in AUDIO_EXTENSIONS:
                has_audio = True
                break
    if not has_audio and ("[audio]" in body or "voice note" in body):
        has_audio = True

    return is_system, is_internal, has_audio