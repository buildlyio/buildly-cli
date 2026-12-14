"""Tests for Buildly Labs client and data models."""
import pytest
from unittest.mock import patch, MagicMock
from buildly.labs.models import (
    SyncPayload, DeploymentInfo, LabsRef, Recommendations
)
from buildly.labs.client import LabsClient


# ── Models ────────────────────────────────────────────────────────────────

class TestSyncPayload:
    def test_to_dict_has_expected_keys(self):
        p = SyncPayload(
            project_name="my-app",
            repo_url="https://github.com/team/my-app",
            branch="main",
            commit="abc123",
            framework="vite",
        )
        d = p.to_dict()
        assert d["project_name"] == "my-app"
        assert d["repo_url"] == "https://github.com/team/my-app"
        assert d["branch"] == "main"
        assert d["commit"] == "abc123"
        assert d["framework"] == "vite"

    def test_to_dict_has_deployment_key(self):
        p = SyncPayload()
        d = p.to_dict()
        assert "deployment" in d
        assert "target" in d["deployment"]

    def test_to_dict_has_buildly_labs_key(self):
        p = SyncPayload()
        d = p.to_dict()
        assert "buildly_labs" in d
        assert "project_id" in d["buildly_labs"]

    def test_to_dict_has_recommendations_key(self):
        p = SyncPayload()
        d = p.to_dict()
        assert "recommendations" in d
        assert "features" in d["recommendations"]
        assert "issues" in d["recommendations"]
        assert "risks" in d["recommendations"]

    def test_deployment_info_defaults(self):
        d = DeploymentInfo()
        assert d.target == ""
        assert d.url == ""
        assert d.status == ""

    def test_labs_ref_defaults(self):
        r = LabsRef()
        assert r.project_id == ""
        assert r.environment == "dev"

    def test_recommendations_defaults(self):
        r = Recommendations()
        assert r.features == []
        assert r.issues == []
        assert r.risks == []
        assert r.marketplace_fit == ""

    def test_full_payload_round_trip(self):
        p = SyncPayload(
            project_name="test",
            framework="nextjs",
            deployment=DeploymentInfo(target="gcp", url="https://app.run.app", status="healthy"),
            buildly_labs=LabsRef(project_id="proj-123", environment="prod"),
            recommendations=Recommendations(features=["auth"], issues=["perf"], marketplace_fit="good"),
        )
        d = p.to_dict()
        assert d["deployment"]["target"] == "gcp"
        assert d["deployment"]["url"] == "https://app.run.app"
        assert d["buildly_labs"]["project_id"] == "proj-123"
        assert d["buildly_labs"]["environment"] == "prod"
        assert d["recommendations"]["features"] == ["auth"]
        assert d["recommendations"]["marketplace_fit"] == "good"


# ── LabsClient ────────────────────────────────────────────────────────────

class TestLabsClient:
    def setup_method(self):
        self.client = LabsClient(api_url="https://labs.buildly.io/api", api_key="test-key")

    def test_is_configured_true_with_key(self):
        assert self.client.is_configured() is True

    def test_is_configured_false_without_key(self):
        c = LabsClient(api_url="https://labs.buildly.io/api", api_key="")
        assert c.is_configured() is False

    def _mock_response(self, status_code: int):
        r = MagicMock()
        r.status_code = status_code
        return r

    def test_sync_deployment_returns_true_on_200(self):
        payload = SyncPayload(project_name="app", framework="vite")
        with patch("requests.post", return_value=self._mock_response(200)):
            result = self.client.sync_deployment(payload)
        assert result is True

    def test_sync_deployment_returns_true_on_201(self):
        payload = SyncPayload(project_name="app", framework="vite")
        with patch("requests.post", return_value=self._mock_response(201)):
            result = self.client.sync_deployment(payload)
        assert result is True

    def test_sync_deployment_returns_false_on_error(self):
        payload = SyncPayload(project_name="app", framework="vite")
        with patch("requests.post", return_value=self._mock_response(500)):
            result = self.client.sync_deployment(payload)
        assert result is False

    def test_sync_deployment_returns_false_on_connection_error(self, capsys):
        import requests as req
        payload = SyncPayload(project_name="app", framework="vite")
        with patch("requests.post", side_effect=req.exceptions.ConnectionError()):
            result = self.client.sync_deployment(payload)
        assert result is False

    def test_sync_deployment_sends_correct_payload(self):
        payload = SyncPayload(project_name="my-app", framework="fastapi")
        with patch("requests.post", return_value=self._mock_response(200)) as m:
            self.client.sync_deployment(payload)
        call_kwargs = m.call_args[1]
        assert call_kwargs["json"]["project_name"] == "my-app"
        assert call_kwargs["json"]["framework"] == "fastapi"

    def test_link_project_returns_true_on_200(self):
        with patch("requests.post", return_value=self._mock_response(200)):
            result = self.client.link_project("proj-123")
        assert result is True

    def test_link_project_returns_false_on_error(self):
        with patch("requests.post", return_value=self._mock_response(404)):
            result = self.client.link_project("proj-123")
        assert result is False

    def test_create_feature_recommendations_posts(self):
        with patch("requests.post", return_value=self._mock_response(201)) as m:
            result = self.client.create_feature_recommendations("proj-123", ["auth", "billing"])
        assert result is True
        body = m.call_args[1]["json"]
        assert body["features"] == ["auth", "billing"]

    def test_create_issue_recommendations_posts(self):
        with patch("requests.post", return_value=self._mock_response(200)) as m:
            result = self.client.create_issue_recommendations("proj-123", ["slow login"])
        assert result is True
        body = m.call_args[1]["json"]
        assert body["issues"] == ["slow login"]

    def test_sync_debug_report_posts(self):
        report = {"errors": ["TypeError: x is undefined"]}
        with patch("requests.post", return_value=self._mock_response(200)) as m:
            result = self.client.sync_debug_report("proj-123", report)
        assert result is True
        body = m.call_args[1]["json"]
        assert "errors" in body

    def test_auth_header_sent(self):
        payload = SyncPayload()
        with patch("requests.post", return_value=self._mock_response(200)) as m:
            self.client.sync_deployment(payload)
        headers = m.call_args[1]["headers"]
        assert headers["Authorization"] == "Token test-key"

    def test_api_url_configurable(self):
        client = LabsClient(api_url="https://staging.buildly.io/api", api_key="key")
        payload = SyncPayload()
        with patch("requests.post", return_value=self._mock_response(200)) as m:
            client.sync_deployment(payload)
        assert "staging.buildly.io" in m.call_args[0][0]
