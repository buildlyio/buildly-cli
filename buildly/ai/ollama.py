"""Ollama AI provider (local or network)."""
import requests
from .base import AIProvider

DEFAULT_HOST = "http://localhost:11434"


class OllamaProvider(AIProvider):
    def __init__(self, host: str = DEFAULT_HOST, model: str = "qwen2.5-coder:7b"):
        self.host = host.rstrip("/")
        self.model = model

    def is_available(self) -> bool:
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def _chat(self, prompt: str) -> str:
        try:
            r = requests.post(
                f"{self.host}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=120,
            )
            r.raise_for_status()
            return r.json().get("response", "").strip()
        except requests.exceptions.ConnectionError:
            return f"[Error] Cannot connect to Ollama at {self.host}. Is it running?"
        except Exception as e:
            return f"[Error] {e}"

    def summarize_project(self, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        return self._chat(
            f"You are a helpful deployment assistant. Summarize this project in 3-5 sentences "
            f"including what it does, how to run it, and what it needs before deploying.\n\n{ctx_str}"
        )

    def answer_question(self, question: str, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        return self._chat(
            f"You are a helpful deployment assistant for this project:\n\n{ctx_str}\n\n"
            f"Question: {question}\n\nAnswer concisely and practically."
        )

    def generate_fix_plan(self, project_context: dict, errors: list) -> str:
        ctx_str = self._context_to_prompt(project_context)
        error_str = "\n".join(f"- {e}" for e in errors)
        return self._chat(
            f"You are a deployment expert. Given this project:\n\n{ctx_str}\n\n"
            f"These issues were found:\n{error_str}\n\n"
            f"Provide a numbered step-by-step fix plan. Be specific and actionable."
        )

    def deployment_recommendation(self, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        return self._chat(
            f"You are a cloud deployment expert. Given this project:\n\n{ctx_str}\n\n"
            f"Recommend the best deployment target (GCP Cloud Run, AWS App Runner, "
            f"DigitalOcean App Platform, or local Docker) and explain why in 3-4 sentences."
        )

    def labs_summary(self, project_context: dict) -> dict:
        ctx_str = self._context_to_prompt(project_context)
        response = self._chat(
            f"Given this project:\n\n{ctx_str}\n\n"
            f"List 3 potential Buildly Labs features, 2 likely issues to track, and 1 sentence "
            f"on marketplace fit. Format as: FEATURES: ... | ISSUES: ... | MARKETPLACE: ..."
        )
        return {"raw": response}
