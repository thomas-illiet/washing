"""Tests for build-time product version metadata generation."""

import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_build_version_file_writes_product_metadata(tmp_path) -> None:
    """The build helper should write the JSON contract consumed by the API."""
    project_file = tmp_path / "pyproject.toml"
    output_file = tmp_path / "version.json"
    project_file.write_text(
        """
        [project]
        name = "metrics-collector"
        version = "1.2.3"
        """,
        encoding="utf-8",
    )

    subprocess.run(
        [
            sys.executable,
            "scripts/build_version_file.py",
            "--project-file",
            str(project_file),
            "--output",
            str(output_file),
            "--commit-id",
            "abc123def456",
            "--build-date",
            "2026-05-19T08:30:00Z",
        ],
        cwd=PROJECT_ROOT,
        check=True,
    )

    assert json.loads(output_file.read_text(encoding="utf-8")) == {
        "commit_id": "abc123def456",
        "build_date": "2026-05-19T08:30:00Z",
        "version_number": "1.2.3",
    }
