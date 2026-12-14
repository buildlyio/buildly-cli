"""Tests for deployment providers (local, GCP, AWS, DigitalOcean)."""
import pytest
from unittest.mock import patch, MagicMock, call
from pathlib import Path

BASE_DEPLOY_CFG = {
    "app": {"name": "test-app", "port": 8080},
    "build": {"command": "npm run build"},
    "run": {"command": "npm start"},
    "deploy": {
        "targets": {
            "gcp": {"provider": "cloud-run", "region": "us-west1"},
            "aws": {"provider": "app-runner", "region": "us-west-2"},
            "digitalocean": {"provider": "app-platform", "region": "nyc1"},
        }
    },
    "_git": {"repo_url": "https://github.com/team/app", "branch": "main"},
}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


# ── LocalProvider ─────────────────────────────────────────────────────────

class TestLocalProvider:
    def setup_method(self):
        from buildly.providers.local import LocalProvider
        self.p = LocalProvider()

    def test_deploy_fails_without_docker(self, capsys):
        with patch("shutil.which", return_value=None):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False
        assert "Docker" in capsys.readouterr().out

    def test_deploy_fails_without_dockerfile(self, capsys):
        with patch("shutil.which", return_value="/usr/bin/docker"):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False
        assert "Dockerfile" in capsys.readouterr().out

    def test_deploy_builds_and_runs(self, tmp_path, capsys):
        (tmp_path / "Dockerfile").write_text("FROM ubuntu")

        build_result = MagicMock(returncode=0)
        run_result = MagicMock(returncode=0)
        rm_result = MagicMock(returncode=0)

        call_results = [build_result, rm_result, run_result]

        def subprocess_run(cmd, **kwargs):
            return call_results.pop(0)

        with patch("shutil.which", return_value="/usr/bin/docker"):
            with patch("subprocess.run", side_effect=subprocess_run) as m:
                result = self.p.deploy(BASE_DEPLOY_CFG)

        assert result is True

    def test_deploy_fails_on_build_failure(self, tmp_path, capsys):
        (tmp_path / "Dockerfile").write_text("FROM ubuntu")
        build_result = MagicMock(returncode=1)

        with patch("shutil.which", return_value="/usr/bin/docker"):
            with patch("subprocess.run", return_value=build_result):
                result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False

    def test_status_returns_container_state(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "running"
        with patch("subprocess.run", return_value=mock_result):
            status = self.p.status(BASE_DEPLOY_CFG)
        assert status["state"] == "running"
        assert status["container"] == "test-app"

    def test_status_not_found(self):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        with patch("subprocess.run", return_value=mock_result):
            status = self.p.status(BASE_DEPLOY_CFG)
        assert status["state"] == "not found"


# ── GCPProvider ───────────────────────────────────────────────────────────

class TestGCPProvider:
    def setup_method(self):
        from buildly.providers.gcp import GCPProvider
        self.p = GCPProvider()

    def test_deploy_fails_without_gcloud(self, capsys):
        with patch("shutil.which", return_value=None):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False
        out = capsys.readouterr().out
        assert "gcloud" in out.lower()

    def test_deploy_calls_gcloud_run_deploy(self):
        mock_result = MagicMock(returncode=0)
        with patch("shutil.which", return_value="/usr/bin/gcloud"):
            with patch("subprocess.run", return_value=mock_result) as m:
                result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is True
        args = m.call_args[0][0]
        assert "gcloud" in args[0]
        assert "run" in args
        assert "deploy" in args

    def test_deploy_uses_configured_region(self):
        mock_result = MagicMock(returncode=0)
        with patch("shutil.which", return_value="/usr/bin/gcloud"):
            with patch("subprocess.run", return_value=mock_result) as m:
                self.p.deploy(BASE_DEPLOY_CFG)
        args = m.call_args[0][0]
        assert "us-west1" in args

    def test_deploy_returns_false_on_gcloud_error(self):
        mock_result = MagicMock(returncode=1)
        with patch("shutil.which", return_value="/usr/bin/gcloud"):
            with patch("subprocess.run", return_value=mock_result):
                result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False

    def test_status_returns_url(self):
        mock_result = MagicMock(returncode=0)
        mock_result.stdout = "https://test-app.run.app\n"
        with patch("shutil.which", return_value="/usr/bin/gcloud"):
            with patch("subprocess.run", return_value=mock_result):
                status = self.p.status(BASE_DEPLOY_CFG)
        assert status["url"] == "https://test-app.run.app"
        assert status["region"] == "us-west1"

    def test_status_no_gcloud(self):
        with patch("shutil.which", return_value=None):
            status = self.p.status(BASE_DEPLOY_CFG)
        assert "error" in status


# ── AWSProvider ───────────────────────────────────────────────────────────

class TestAWSProvider:
    def setup_method(self):
        from buildly.providers.aws import AWSProvider
        self.p = AWSProvider()

    def test_deploy_fails_without_aws_cli(self, capsys):
        with patch("shutil.which", return_value=None):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False
        assert "AWS" in capsys.readouterr().out

    def test_deploy_prints_guidance_when_cli_present(self, capsys):
        with patch("shutil.which", return_value="/usr/bin/aws"):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        out = capsys.readouterr().out
        assert "App Runner" in out

    def test_status_returns_info(self):
        status = self.p.status(BASE_DEPLOY_CFG)
        assert isinstance(status, dict)
        assert "note" in status or "output" in status


# ── DigitalOceanProvider ──────────────────────────────────────────────────

class TestDigitalOceanProvider:
    def setup_method(self):
        from buildly.providers.digitalocean import DigitalOceanProvider
        self.p = DigitalOceanProvider()

    def test_deploy_fails_without_doctl(self, capsys):
        with patch("shutil.which", return_value=None):
            result = self.p.deploy(BASE_DEPLOY_CFG)
        assert result is False
        out = capsys.readouterr().out
        assert "doctl" in out.lower()

    def test_deploy_creates_app_spec(self, tmp_path):
        mock_result = MagicMock(returncode=0)
        with patch("shutil.which", return_value="/usr/bin/doctl"):
            with patch("subprocess.run", return_value=mock_result):
                self.p.deploy(BASE_DEPLOY_CFG)
        assert (tmp_path / ".buildly" / "do-app-spec.yaml").exists()

    def test_deploy_app_spec_contains_app_name(self, tmp_path):
        import yaml
        mock_result = MagicMock(returncode=0)
        with patch("shutil.which", return_value="/usr/bin/doctl"):
            with patch("subprocess.run", return_value=mock_result):
                self.p.deploy(BASE_DEPLOY_CFG)
        spec = yaml.safe_load((tmp_path / ".buildly" / "do-app-spec.yaml").read_text())
        assert spec["name"] == "test-app"

    def test_deploy_calls_doctl_apps_create(self):
        mock_result = MagicMock(returncode=0)
        with patch("shutil.which", return_value="/usr/bin/doctl"):
            with patch("subprocess.run", return_value=mock_result) as m:
                self.p.deploy(BASE_DEPLOY_CFG)
        args = m.call_args[0][0]
        assert "doctl" in args
        assert "apps" in args
        assert "create" in args

    def test_status_no_doctl(self):
        with patch("shutil.which", return_value=None):
            status = self.p.status(BASE_DEPLOY_CFG)
        assert "error" in status

    def test_status_calls_doctl_list(self):
        mock_result = MagicMock(returncode=0)
        mock_result.stdout = "abc123  test-app  RUNNING"
        with patch("shutil.which", return_value="/usr/bin/doctl"):
            with patch("subprocess.run", return_value=mock_result):
                status = self.p.status(BASE_DEPLOY_CFG)
        assert "output" in status
        assert "test-app" in status["output"]
