"""Secure file and directory creation helpers.

All Ultron data files under ``~/.openjarvis/`` should be created
through these helpers to ensure consistent, restrictive permissions.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

_ACL_PROTECTED: dict[str, int] = {}


def secure_mkdir(path: Path, mode: int = 0o700) -> Path:
    """Create a directory with restrictive permissions.

    Creates parent directories as needed, then sets *mode* on the
    target directory (even if it already exists).
    """
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, mode)
    return path


def secure_create(path: Path, mode: int = 0o600) -> Path:
    """Ensure a file exists with restrictive permissions.

    Creates the parent directory with ``0o700`` if needed, touches the
    file if it doesn't exist, and sets *mode* on it.
    """
    secure_mkdir(path.parent, mode=0o700)
    if not path.exists():
        path.touch()
    os.chmod(path, mode)
    return path


def secure_protect_file(path: Path) -> Path:
    """Restrict a sensitive file to the current Windows user, SYSTEM and Administrators.

    POSIX permissions are handled by chmod. Windows ignores POSIX mode bits for
    access control, so use the native ACL tool instead. Failure is surfaced rather
    than silently leaving a newly-written secret broadly readable.
    """
    path = Path(path)
    if os.name == "nt" and path.exists():
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            raise
        cache_key = str(path.resolve())
        if _ACL_PROTECTED.get(cache_key) == stamp:
            return path
        username = os.environ.get("USERNAME", "").strip()
        domain = os.environ.get("USERDOMAIN", "").strip()
        if not username:
            raise PermissionError("Cannot determine the current Windows account for file ACL")
        principal = f"{domain}\\{username}" if domain else username
        subprocess.run(
            [
                "icacls", str(path), "/inheritance:r", "/grant:r",
                f"{principal}:(F)", "*S-1-5-18:(F)", "*S-1-5-32-544:(F)",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        _ACL_PROTECTED[cache_key] = stamp
    return path


def secure_protect_directory(path: Path) -> Path:
    """Protect a config directory and make its ACL inherit to child files."""
    path = Path(path)
    if os.name == "nt" and path.exists():
        username = os.environ.get("USERNAME", "").strip()
        domain = os.environ.get("USERDOMAIN", "").strip()
        if not username:
            raise PermissionError("Cannot determine the current Windows account for directory ACL")
        principal = f"{domain}\\{username}" if domain else username
        subprocess.run(
            [
                "icacls", str(path), "/inheritance:r", "/grant:r",
                f"{principal}:(OI)(CI)(F)",
                "*S-1-5-18:(OI)(CI)(F)", "*S-1-5-32-544:(OI)(CI)(F)",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
    return path


def secure_write_text(
    path: Path,
    content: str,
    *,
    mode: int = 0o600,
    encoding: str = "utf-8",
) -> Path:
    """Atomically replace *path* with owner-only text content.

    The temporary file is created in the destination directory so
    :func:`os.replace` remains atomic. Permissions are restricted before
    secret bytes are written, then re-applied after replacement for platforms
    whose replace semantics preserve the destination's prior mode.
    """
    secure_mkdir(path.parent, mode=0o700)
    secure_protect_directory(path.parent)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    temporary_path = Path(temporary_name)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
        os.chmod(path, mode)
        secure_protect_file(path)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        temporary_path.unlink(missing_ok=True)
        raise
    return path


def secure_write_json(path: Path, payload: Any, *, mode: int = 0o600) -> Path:
    """Atomically persist JSON with restrictive permissions."""
    return secure_write_text(
        path,
        json.dumps(payload, indent=2),
        mode=mode,
        encoding="utf-8",
    )
