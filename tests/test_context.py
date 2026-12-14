"""Tests for .buildly/ context file generation."""
import pytest
from pathlib import Path
from unittest.mock import patch
from buildly.context import write_context_files

BASE_CTX = {
    "project_name": "my-app",
    "framework": "vite",
    "language": "javascript",
    "package_manager": "npm",
    "build_command": "npm run build",
    "dev_command": "npm run dev",
    "port": 5173,
    "database": "supabase",
    "git": {"repo_url": "https://github.com/team/my-app", "branch": "main", "commit": "abc123"},
    "env_vars": ["SUPABASE_URL", "SUPABASE_ANON_KEY"],
    "has_dockerfile": True,
    "has_docker_compose": False,
    "has_tests": True,
    "has_env_example": True,
}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def _write(ctx=None):
    def side_effect(cmd, **kwargs):
        if "rev-parse" in cmd:
            return b".git"
        return b""
    with patch("subprocess.check_output", side_effect=side_effect):
        write_context_files(ctx or BASE_CTX)


def test_creates_buildly_dir(tmp_path):
    _write()
    assert (tmp_path / ".buildly").is_dir()


def test_creates_context_md(tmp_path):
    _write()
    assert (tmp_path / ".buildly" / "context.md").exists()


def test_creates_deployment_check_md(tmp_path):
    _write()
    assert (tmp_path / ".buildly" / "deployment-check.md").exists()


def test_creates_debug_report_md(tmp_path):
    _write()
    assert (tmp_path / ".buildly" / "debug-report.md").exists()


def test_creates_labs_sync_md(tmp_path):
    _write()
    assert (tmp_path / ".buildly" / "labs-sync.md").exists()


def test_context_md_contains_framework(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "context.md").read_text()
    assert "vite" in content


def test_context_md_contains_project_name(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "context.md").read_text()
    assert "my-app" in content


def test_context_md_contains_env_vars(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "context.md").read_text()
    assert "SUPABASE_URL" in content
    assert "SUPABASE_ANON_KEY" in content


def test_context_md_contains_git_info(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "context.md").read_text()
    assert "main" in content
    assert "abc123" in content


def test_context_md_contains_commands(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "context.md").read_text()
    assert "npm run build" in content
    assert "npm run dev" in content


def test_deployment_check_md_has_check_markers(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "deployment-check.md").read_text()
    assert any(marker in content for marker in ("✓", "⚠", "✗"))


def test_labs_sync_md_mentions_labs(tmp_path):
    _write()
    content = (tmp_path / ".buildly" / "labs-sync.md").read_text()
    assert "Labs" in content or "labs" in content


def test_idempotent_on_second_write(tmp_path):
    _write()
    first = (tmp_path / ".buildly" / "context.md").read_text()
    _write()
    second = (tmp_path / ".buildly" / "context.md").read_text()
    assert first == second
