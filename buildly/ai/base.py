"""Abstract AI provider interface."""
from abc import ABC, abstractmethod


class AIProvider(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def summarize_project(self, project_context: dict) -> str:
        pass

    @abstractmethod
    def answer_question(self, question: str, project_context: dict) -> str:
        pass

    @abstractmethod
    def generate_fix_plan(self, project_context: dict, errors: list) -> str:
        pass

    @abstractmethod
    def deployment_recommendation(self, project_context: dict) -> str:
        pass

    @abstractmethod
    def labs_summary(self, project_context: dict) -> dict:
        pass

    def _context_to_prompt(self, project_context: dict) -> str:
        ctx = project_context
        git = ctx.get("git", {})
        return (
            f"Project: {ctx.get('project_name', 'unknown')}\n"
            f"Framework: {ctx.get('framework', 'unknown')}\n"
            f"Language: {ctx.get('language', 'unknown')}\n"
            f"Build command: {ctx.get('build_command', 'none')}\n"
            f"Dev command: {ctx.get('dev_command', 'none')}\n"
            f"Database: {ctx.get('database', 'unknown')}\n"
            f"Dockerfile: {'yes' if ctx.get('has_dockerfile') else 'no'}\n"
            f"Repo: {git.get('repo_url', 'unknown')}\n"
            f"Branch: {git.get('branch', 'unknown')}\n"
            f"Env vars: {', '.join(ctx.get('env_vars', []))}\n"
        )
