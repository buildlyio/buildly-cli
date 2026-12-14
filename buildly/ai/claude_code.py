"""Claude Code AI provider — prepares context files for Claude Code to consume."""
import shutil
import subprocess
from pathlib import Path
from .base import AIProvider
from ..config import config_dir


class ClaudeCodeProvider(AIProvider):
    def is_available(self) -> bool:
        return shutil.which("claude") is not None

    def _write_prompt_file(self, content: str) -> Path:
        d = config_dir()
        d.mkdir(exist_ok=True)
        p = d / "claude-prompt.md"
        p.write_text(content)
        return p

    def _run_claude(self, prompt: str) -> str:
        if not self.is_available():
            return "[Error] Claude Code (claude) not found in PATH. Install it first."
        try:
            result = subprocess.run(
                ["claude", "--print", prompt],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return f"[Error] Claude Code exited with code {result.returncode}: {result.stderr.strip()}"
        except subprocess.TimeoutExpired:
            return "[Error] Claude Code timed out."
        except Exception as e:
            return f"[Error] {e}"

    def summarize_project(self, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        prompt_file = self._write_prompt_file(
            f"Read .buildly/context.md and summarize this project in 3-5 sentences.\n\n"
            f"Context:\n{ctx_str}"
        )
        return (
            f"Context written to {prompt_file}.\n"
            f"Run: claude --print \"$(cat {prompt_file})\"\n\n"
            + self._run_claude(
                f"Summarize this project in 3-5 sentences:\n{ctx_str}"
            )
        )

    def answer_question(self, question: str, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        return self._run_claude(
            f"Project context:\n{ctx_str}\n\nQuestion: {question}\n\nAnswer concisely."
        )

    def generate_fix_plan(self, project_context: dict, errors: list) -> str:
        ctx_str = self._context_to_prompt(project_context)
        error_str = "\n".join(f"- {e}" for e in errors)
        return self._run_claude(
            f"Project:\n{ctx_str}\n\nIssues found:\n{error_str}\n\n"
            f"Provide a numbered step-by-step fix plan."
        )

    def deployment_recommendation(self, project_context: dict) -> str:
        ctx_str = self._context_to_prompt(project_context)
        return self._run_claude(
            f"Project:\n{ctx_str}\n\nRecommend the best deployment target and explain why."
        )

    def labs_summary(self, project_context: dict) -> dict:
        ctx_str = self._context_to_prompt(project_context)
        response = self._run_claude(
            f"Project:\n{ctx_str}\n\n"
            f"List potential Buildly Labs features, issues, and marketplace fit."
        )
        return {"raw": response}
