"""Tests for AI provider implementations."""
import pytest
from unittest.mock import patch, MagicMock

BASE_CTX = {
    "project_name": "my-app",
    "framework": "vite",
    "language": "javascript",
    "package_manager": "npm",
    "build_command": "npm run build",
    "dev_command": "npm run dev",
    "port": 5173,
    "database": "supabase",
    "git": {"repo_url": "https://github.com/team/my-app", "branch": "main", "commit": "abc"},
    "env_vars": ["SUPABASE_URL"],
    "has_dockerfile": False,
}


# ── NoopProvider ──────────────────────────────────────────────────────────

class TestNoopProvider:
    def setup_method(self):
        from buildly.ai.noop import NoopProvider
        self.p = NoopProvider()

    def test_is_available(self):
        assert self.p.is_available() is True

    def test_summarize_includes_framework(self):
        result = self.p.summarize_project(BASE_CTX)
        assert "vite" in result.lower()

    def test_summarize_includes_project_name(self):
        result = self.p.summarize_project(BASE_CTX)
        assert "my-app" in result

    def test_answer_question_returns_string(self):
        result = self.p.answer_question("What is this?", BASE_CTX)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_answer_question_echoes_question(self):
        result = self.p.answer_question("How do I deploy?", BASE_CTX)
        assert "How do I deploy?" in result

    def test_generate_fix_plan_lists_errors(self):
        errors = ["Missing Dockerfile", "No tests"]
        result = self.p.generate_fix_plan(BASE_CTX, errors)
        assert "Missing Dockerfile" in result
        assert "No tests" in result

    def test_generate_fix_plan_empty_errors(self):
        result = self.p.generate_fix_plan(BASE_CTX, [])
        assert isinstance(result, str)

    def test_deployment_recommendation_vite(self):
        result = self.p.deployment_recommendation(BASE_CTX)
        assert "vite" in result.lower() or "gcp" in result.lower()

    def test_deployment_recommendation_fastapi(self):
        ctx = {**BASE_CTX, "framework": "fastapi"}
        result = self.p.deployment_recommendation(ctx)
        assert "fastapi" in result.lower() or "cloud" in result.lower()

    def test_labs_summary_returns_dict(self):
        result = self.p.labs_summary(BASE_CTX)
        assert isinstance(result, dict)

    def test_labs_summary_has_project_name(self):
        result = self.p.labs_summary(BASE_CTX)
        assert result.get("project_name") == "my-app"


# ── OllamaProvider ────────────────────────────────────────────────────────

class TestOllamaProvider:
    def setup_method(self):
        from buildly.ai.ollama import OllamaProvider
        self.p = OllamaProvider(host="http://localhost:11434", model="qwen2.5-coder:7b")

    def test_is_available_when_reachable(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        with patch("requests.get", return_value=mock_resp):
            assert self.p.is_available() is True

    def test_is_available_false_on_connection_error(self):
        import requests as req
        with patch("requests.get", side_effect=req.exceptions.ConnectionError()):
            assert self.p.is_available() is False

    def test_is_available_false_on_non_200(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 503
        with patch("requests.get", return_value=mock_resp):
            assert self.p.is_available() is False

    def _mock_generate(self, text: str):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"response": text}
        mock_resp.raise_for_status = MagicMock()
        return mock_resp

    def test_summarize_project_calls_api(self):
        with patch("requests.post", return_value=self._mock_generate("This is a Vite app.")) as m:
            result = self.p.summarize_project(BASE_CTX)
        assert result == "This is a Vite app."
        m.assert_called_once()

    def test_answer_question_sends_context_and_question(self):
        with patch("requests.post", return_value=self._mock_generate("Deploy with Docker.")) as m:
            result = self.p.answer_question("How do I deploy?", BASE_CTX)
        assert result == "Deploy with Docker."
        call_json = m.call_args[1]["json"]
        assert "How do I deploy?" in call_json["prompt"]
        assert "my-app" in call_json["prompt"]

    def test_generate_fix_plan_includes_errors_in_prompt(self):
        errors = ["Missing Dockerfile"]
        with patch("requests.post", return_value=self._mock_generate("Step 1: add Dockerfile")) as m:
            result = self.p.generate_fix_plan(BASE_CTX, errors)
        assert "Step 1" in result
        call_json = m.call_args[1]["json"]
        assert "Missing Dockerfile" in call_json["prompt"]

    def test_deployment_recommendation_calls_api(self):
        with patch("requests.post", return_value=self._mock_generate("Use GCP Cloud Run.")):
            result = self.p.deployment_recommendation(BASE_CTX)
        assert "GCP" in result or "Cloud Run" in result

    def test_labs_summary_returns_raw_key(self):
        with patch("requests.post", return_value=self._mock_generate("FEATURES: x | ISSUES: y")):
            result = self.p.labs_summary(BASE_CTX)
        assert "raw" in result

    def test_connection_error_returns_error_string(self):
        import requests as req
        with patch("requests.post", side_effect=req.exceptions.ConnectionError()):
            result = self.p.answer_question("?", BASE_CTX)
        assert "[Error]" in result
        assert "localhost:11434" in result

    def test_uses_configured_model(self):
        with patch("requests.post", return_value=self._mock_generate("ok")) as m:
            self.p.answer_question("?", BASE_CTX)
        call_json = m.call_args[1]["json"]
        assert call_json["model"] == "qwen2.5-coder:7b"

    def test_network_host_used(self):
        from buildly.ai.ollama import OllamaProvider
        p = OllamaProvider(host="http://192.168.1.50:11434", model="llama3")
        with patch("requests.post", return_value=self._mock_generate("ok")) as m:
            p.answer_question("?", BASE_CTX)
        assert "192.168.1.50" in m.call_args[0][0]


# ── ClaudeCodeProvider ────────────────────────────────────────────────────

class TestClaudeCodeProvider:
    def setup_method(self):
        from buildly.ai.claude_code import ClaudeCodeProvider
        self.p = ClaudeCodeProvider()

    def test_is_available_when_claude_in_path(self):
        with patch("shutil.which", return_value="/usr/bin/claude"):
            assert self.p.is_available() is True

    def test_is_available_false_when_not_in_path(self):
        with patch("shutil.which", return_value=None):
            assert self.p.is_available() is False

    def test_answer_question_when_not_available(self):
        with patch("shutil.which", return_value=None):
            result = self.p.answer_question("?", BASE_CTX)
        assert "[Error]" in result
        assert "claude" in result.lower()

    def test_answer_question_calls_claude_binary(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Deploy using Cloud Run."
        with patch("shutil.which", return_value="/usr/bin/claude"):
            with patch("subprocess.run", return_value=mock_result) as m:
                result = self.p.answer_question("How to deploy?", BASE_CTX)
        assert result == "Deploy using Cloud Run."
        args = m.call_args[0][0]
        assert args[0] == "claude"
        assert "--print" in args

    def test_answer_question_non_zero_exit_returns_error(self):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "API error"
        with patch("shutil.which", return_value="/usr/bin/claude"):
            with patch("subprocess.run", return_value=mock_result):
                result = self.p.answer_question("?", BASE_CTX)
        assert "[Error]" in result

    def test_generate_fix_plan_calls_claude(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "1. Add Dockerfile\n2. Add tests"
        with patch("shutil.which", return_value="/usr/bin/claude"):
            with patch("subprocess.run", return_value=mock_result):
                result = self.p.generate_fix_plan(BASE_CTX, ["Missing Dockerfile"])
        assert "Dockerfile" in result

    def test_labs_summary_returns_dict(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Feature ideas..."
        with patch("shutil.which", return_value="/usr/bin/claude"):
            with patch("subprocess.run", return_value=mock_result):
                result = self.p.labs_summary(BASE_CTX)
        assert isinstance(result, dict)
