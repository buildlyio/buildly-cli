"""No-AI fallback provider."""
from .base import AIProvider


class NoopProvider(AIProvider):
    def is_available(self) -> bool:
        return True

    def summarize_project(self, project_context: dict) -> str:
        ctx = project_context
        return (
            f"Project: {ctx.get('project_name', 'unknown')}\n"
            f"Framework: {ctx.get('framework', 'unknown')}\n"
            f"Language: {ctx.get('language', 'unknown')}\n\n"
            f"No AI provider configured. Run 'buildly connect-ai' to enable AI features."
        )

    def answer_question(self, question: str, project_context: dict) -> str:
        return (
            f"No AI provider configured. Run 'buildly connect-ai' to enable AI responses.\n\n"
            f"Your question: {question}\n\n"
            f"For deterministic checks, run 'buildly check'."
        )

    def generate_fix_plan(self, project_context: dict, errors: list) -> str:
        lines = ["Fix Plan (no-AI mode — deterministic suggestions):", ""]
        for e in errors:
            lines.append(f"- {e}")
        lines += [
            "",
            "Connect an AI provider for detailed guidance: buildly connect-ai",
        ]
        return "\n".join(lines)

    def deployment_recommendation(self, project_context: dict) -> str:
        framework = project_context.get("framework", "unknown")
        recs = {
            "vite": "GCP Cloud Run (static build) or DigitalOcean App Platform",
            "nextjs": "Vercel or GCP Cloud Run",
            "fastapi": "GCP Cloud Run or AWS App Runner",
            "django": "GCP Cloud Run or AWS App Runner",
            "node": "GCP Cloud Run or DigitalOcean App Platform",
        }
        rec = recs.get(framework, "GCP Cloud Run (general purpose)")
        return f"Recommended for {framework}: {rec}\n\nRun 'buildly connect-ai' for personalized recommendations."

    def labs_summary(self, project_context: dict) -> dict:
        return {
            "project_name": project_context.get("project_name", "unknown"),
            "framework": project_context.get("framework", "unknown"),
            "note": "Connect AI for feature/issue recommendations.",
        }
