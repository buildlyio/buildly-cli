# Legacy App Generation

The original Buildly CLI focused on generating Django and FastAPI microservices for use with Buildly Core. This functionality is preserved and available via:

```bash
buildly legacy django
buildly legacy fastapi
```

Or by running the shell scripts directly from the repo root:

```bash
bash django.sh   # AI-assisted Django microservice generator
bash fastapi.sh  # AI-assisted FastAPI microservice generator
bash dev.sh      # Buildly Core + Kubernetes + Helm setup
```

## When to use legacy generation

- You are building a new Buildly Core microservice
- You need a standalone Django REST API with Docker and Swagger
- You are setting up a full Kubernetes/Minikube development environment
- You are contributing to the Buildly marketplace

## When NOT to use legacy generation

If you already have an existing app (built with Cursor, Lovable, Bolt, Claude Code, or locally), use the new primary flow instead:

```bash
buildly init
buildly inspect
buildly check
buildly deploy --target local
```
