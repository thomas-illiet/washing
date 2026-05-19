"""Generate product version metadata for container images."""

from __future__ import annotations

import argparse
import json
import os
import tomllib
from datetime import UTC, datetime
from pathlib import Path


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Generate the product version metadata JSON file.")
    parser.add_argument("--project-file", type=Path, default=Path("pyproject.toml"))
    parser.add_argument("--output", type=Path, default=Path("version.json"))
    parser.add_argument("--commit-id", default=os.getenv("PRODUCT_COMMIT_ID") or "unknown")
    parser.add_argument("--build-date", default=os.getenv("PRODUCT_BUILD_DATE"))
    return parser.parse_args()


def utc_now_iso() -> str:
    """Return the current UTC time in the product metadata format."""
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def project_version(project_file: Path) -> str:
    """Read the package version from pyproject.toml."""
    with project_file.open("rb") as file:
        return tomllib.load(file)["project"]["version"]


def main() -> None:
    """Write the product version metadata JSON file."""
    args = parse_args()
    metadata = {
        "commit_id": args.commit_id,
        "build_date": args.build_date or utc_now_iso(),
        "version_number": project_version(args.project_file),
    }
    args.output.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
