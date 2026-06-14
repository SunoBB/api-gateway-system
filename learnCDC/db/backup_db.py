#!/usr/bin/env python3
"""Utility script để sao lưu dữ liệu PostgreSQL vào thư mục `database/backups`."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy.engine import URL
from sqlalchemy.engine.url import make_url

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BACKUP_DIR = REPO_ROOT / "database" / "backups"

SERVER_VERSION_RE = re.compile(r"server version:\s*([0-9]+(?:\.[0-9]+)?)")
PG_DUMP_VERSION_RE = re.compile(r"pg_dump version:\s*([0-9]+(?:\.[0-9]+)?)")


def load_environment() -> None:
    """Nạp biến môi trường từ các tệp .env khả dụng."""
    candidates = [REPO_ROOT / "be" / ".env", REPO_ROOT / ".env"]
    for env_file in candidates:
        if env_file.exists():
            load_dotenv(env_file, override=False)


def build_database_url(raw_url: Optional[str]) -> URL:
    """Trả về URL kết nối PostgreSQL đã chuẩn hoá."""
    if raw_url:
        url = make_url(raw_url)
        if "+" in url.drivername:
            driver = url.drivername.split("+", 1)[0]
            url = url.set(drivername=driver)
        return url

    host = os.getenv("DB_HOST", "localhost") or "localhost"
    database = os.getenv("DB_NAME")
    if not database:
        raise ValueError(
            "Không tìm thấy DB_NAME trong biến môi trường và DB_URL chưa được cấu hình."
        )

    username = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    port = os.getenv("DB_PORT")
    port_int = int(port) if port else None

    return URL.create(
        drivername="postgresql",
        username=username or None,
        password=password or None,
        host=host,
        port=port_int,
        database=database,
    )


def ensure_backup_dir(path: Path) -> None:
    """Tạo thư mục đích nếu chưa tồn tại."""
    path.mkdir(parents=True, exist_ok=True)


def build_backup_filename(prefix: str = "backup") -> str:
    timestamp = dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.dump"


def resolve_pg_dump_bin(cli_value: Optional[str]) -> str:
    """Xác định lệnh pg_dump sử dụng (CLI > env > mặc định)."""
    candidate = cli_value or os.getenv("PG_DUMP_BIN")
    return candidate or "pg_dump"


def run_backup(
    url: URL,
    output_dir: Path,
    file_name: Optional[str],
    prefix: str = "backup",
    pg_dump_bin: str = "pg_dump",
) -> Path:
    ensure_backup_dir(output_dir)
    backup_path = output_dir / (file_name or build_backup_filename(prefix))

    cmd = [
        pg_dump_bin,
        "--format",
        "c",
        "--file",
        str(backup_path),
        "--no-owner",
    ]

    if url.host:
        cmd.extend(["--host", url.host])
    if url.port:
        cmd.extend(["--port", str(url.port)])
    if url.username:
        cmd.extend(["--username", url.username])

    db_name = url.database
    if not db_name:
        raise ValueError("URL kết nối không chứa tên database")
    cmd.extend(["--dbname", db_name])

    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password

    try:
        subprocess.run(
            cmd,
            check=True,
            env=env,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Không tìm thấy lệnh `{pg_dump_bin}`. Hãy cài đặt PostgreSQL client tools phù hợp."
        ) from exc
    except subprocess.CalledProcessError as exc:
        stdout = (exc.stdout or "").strip()
        stderr = (exc.stderr or "").strip()
        details = "\n".join(filter(None, [stdout, stderr]))

        mismatch = "server version" in details and "pg_dump version" in details
        if mismatch:
            server_match = SERVER_VERSION_RE.search(details)
            dump_match = PG_DUMP_VERSION_RE.search(details)
            server_version = server_match.group(1) if server_match else "?"
            dump_version = dump_match.group(1) if dump_match else "?"
            message = (
                "Phiên bản pg_dump không tương thích với PostgreSQL server. "
                "Hãy cài đặt pg_dump cùng major version với server "
                f"(server: {server_version}, pg_dump: {dump_version})."
            )
            if details:
                message = f"{message}\nChi tiết: {details}"
            raise RuntimeError(message) from exc

        message = details or f"pg_dump thất bại với mã trả về {exc.returncode}"
        raise RuntimeError(message) from exc

    return backup_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tạo bản sao lưu PostgreSQL bằng pg_dump và lưu vào thư mục backups",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_BACKUP_DIR,
        help="Thư mục chứa file backup (mặc định: database/backups)",
    )
    parser.add_argument(
        "--filename",
        type=str,
        default=None,
        help="Tên file backup (mặc định: backup_<timestamp>.dump)",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        default="backup",
        help="Tiền tố sử dụng khi tự động tạo tên file",
    )
    parser.add_argument(
        "--pg-dump-bin",
        type=str,
        default=None,
        help="Đường dẫn tuỳ chỉnh tới lệnh pg_dump (ưu tiên hơn biến PG_DUMP_BIN)",
    )
    return parser.parse_args()


def main() -> int:
    load_environment()
    args = parse_args()

    raw_url = os.getenv("DB_URL")
    try:
        db_url = build_database_url(raw_url)
    except Exception as exc:  # noqa: BLE001 - hiển thị thông báo thân thiện
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    pg_dump_bin = resolve_pg_dump_bin(args.pg_dump_bin)

    try:
        backup_path = run_backup(
            db_url,
            args.output_dir,
            args.filename,
            args.prefix,
            pg_dump_bin,
        )
    except Exception as exc:  # noqa: BLE001 - trình bày lỗi cho CLI
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(f"Backup thành công: {backup_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
