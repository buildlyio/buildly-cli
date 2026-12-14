# Buildly CLI

**Understand, debug, deploy, monitor, and grow apps created with Cursor, Claude Code, Lovable, Bolt, or local development.**

Buildly CLI connects local projects to Claude Code, local Ollama, network Ollama, cloud deployment providers, and Buildly Labs.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![GitHub Stars](https://img.shields.io/github/stars/buildlyio/buildly-cli)](https://github.com/buildlyio/buildly-cli/stargazers)
[![Discord](https://img.shields.io/badge/Discord-Join%20Community-7289da)](https://discord.com/channels/908423956908896386/908424004916895804)

```
Local app / GitHub repo
        ↓
Buildly CLI
        ↓
Claude Code, local Ollama, or network Ollama
        ↓
GCP / AWS / DigitalOcean / local Docker
        ↓
Buildly Labs API
```

---

## Quick Start

```bash
git clone https://github.com/team/my-app.git
cd my-app

pip install -e /path/to/buildly-cli

buildly init
buildly connect-ai --provider ollama --model qwen2.5-coder:7b
buildly inspect
buildly ask "What is this app and how do I run it?"
buildly check
buildly deploy --target local
buildly monitor
buildly labs sync
```

---

## Installation

```bash
git clone https://github.com/buildlyio/buildly-cli.git
cd buildly-cli
pip install -e .
```

**Requirements:** Python 3.9+, pip

---

## Commands

| Command | Description |
|---------|-------------|
| `buildly init` | Initialize Buildly CLI inside an existing project |
| `buildly connect-ai` | Configure an AI provider |
| `buildly inspect` | Detect framework, language, config, and git info |
| `buildly ask "..."` | Ask the AI a question about your project |
| `buildly check` | Run deterministic deployment readiness checks |
| `buildly fix-plan` | Generate a step-by-step fix plan for issues |
| `buildly deploy --target local` | Deploy locally with Docker |
| `buildly deploy --target gcp` | Deploy to GCP Cloud Run |
| `buildly deploy --target aws` | Deploy to AWS App Runner |
| `buildly deploy --target digitalocean` | Deploy to DigitalOcean App Platform |
| `buildly monitor` | Check deployed app health |
| `buildly labs link` | Link project to Buildly Labs |
| `buildly labs sync` | Push project/deployment intelligence to Buildly Labs |
| `buildly legacy django` | Run legacy Django microservice generator |
| `buildly legacy fastapi` | Run legacy FastAPI microservice generator |

---

## AI Provider Examples

### Local Ollama

```bash
buildly connect-ai --provider ollama --model qwen2.5-coder:7b
buildly ask "How do I run this locally?"
buildly ask "What is missing before deploying this?"
buildly fix-plan
```

### Network Ollama (GPU server on LAN)

```bash
buildly connect-ai --provider ollama --host http://192.168.1.50:11434 --model qwen2.5-coder:7b
buildly ask "Review this project for deployment risks."
```

### Claude Code

```bash
buildly connect-ai --provider claude-code
buildly ask "Create a deployment readiness plan for this app."
buildly fix-plan
```

### No AI (deterministic mode)

```bash
buildly check
buildly deploy --target local
```

---

## Cloud Deploy Examples

```bash
# GCP Cloud Run
buildly deploy --target gcp

# AWS App Runner
buildly deploy --target aws

# DigitalOcean App Platform
buildly deploy --target digitalocean

# Local Docker
buildly deploy --target local
```

---

## Project Files

After `buildly init`, the following files are created:

```
.buildly/
  config.yaml          — AI provider, Labs link, last deploy
  context.md           — Project summary for AI consumption
  deployment-check.md  — Readiness check results
  debug-report.md      — Debug context for AI
  labs-sync.md         — Labs sync summary

deploy.yaml            — App config, build commands, deploy targets
.env.example           — Required environment variables (if missing)
```

---

## Supported Project Types

- Vite
- React
- Next.js
- Node / Express
- FastAPI
- Django
- Python scripts
- Static apps
- Dockerized apps
- Supabase-based apps
- Lovable-exported apps

---

## Buildly Labs Sync

```bash
buildly labs link --project-id PROJECT_ID --api-key BUILDLY_LABS_API_KEY
buildly labs sync
```

Syncs: project name, repo, branch, commit, framework, deployment target, health status, missing setup items, AI recommendations, and marketplace fit.

Configure via environment variables (recommended):

```bash
export BUILDLY_LABS_API_URL=https://labs.buildly.io/api
export BUILDLY_LABS_API_KEY=your-api-key
```

---

## Safety

- Never commit API keys — use `.env` or environment variables
- `.env` is checked at deploy time and flagged if committed to git
- `buildly fix-plan` is advisory by default — use `--apply` to auto-apply
- AI-generated changes are shown before being applied
- Supabase service role key references are flagged as warnings

---

## Legacy App Generation

The original Django and FastAPI microservice generators are preserved:

```bash
buildly legacy django
buildly legacy fastapi
```

Or run the shell scripts directly:

```bash
bash django.sh
bash fastapi.sh
bash dev.sh
```

See [docs/legacy-app-generation.md](docs/legacy-app-generation.md) for full documentation on building Buildly Core microservices.

---

## Project Structure

```
buildly-cli/
  buildly/
    cli.py              — Click CLI entry point
    config.py           — Config loading/saving
    detect.py           — Framework/language/command detection
    check.py            — Deterministic deployment checks
    context.py          — .buildly/ context file generation
    monitor.py          — URL health monitoring
    ai/
      base.py           — AIProvider abstract class
      ollama.py         — Ollama (local + network)
      claude_code.py    — Claude Code integration
      noop.py           — No-AI fallback
    providers/
      base.py           — DeployProvider abstract class
      local.py          — Docker local deployment
      gcp.py            — GCP Cloud Run
      aws.py            — AWS App Runner
      digitalocean.py   — DigitalOcean App Platform
    labs/
      client.py         — Buildly Labs API client
      models.py         — Sync payload data models
    legacy/
      app_generation.py — Legacy script references
  templates/
    Dockerfile.vite
    Dockerfile.next
    Dockerfile.fastapi
    Dockerfile.node
  tests/
  docs/
```

---

## Community & Support

- [Discord](https://discord.com/channels/908423956908896386/908424004916895804)
- [Buildly Collaboration Platform](https://collab.buildly.io)
- [GitHub Issues](https://github.com/buildlyio/buildly-cli/issues)

## License

GPL v3 — see [LICENSE](LICENSE)
