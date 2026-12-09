set shell := ["bash", "-euo", "pipefail", "-c"]
set dotenv-load

compose := "docker compose -f deploy/compose/compose.yaml"

# List recipes
default:
    @just --list

# Install every workspace member and the dev tools, exactly as locked
sync:
    uv sync --all-packages --locked

# Start local infra and wait until it is healthy (compose file lands in 0.2)
up:
    {{ compose }} up -d --wait

# Stop local infra
down:
    {{ compose }} down

# Format and auto-fix lint
fmt:
    uv run ruff format .
    uv run ruff check --fix .

# Lint and check formatting, without changing files
lint:
    uv run ruff check .
    uv run ruff format --check .

# Static type checking (pyrefly, strict preset)
typecheck:
    uv run pyrefly check

# Run tests; extra args go to pytest, e.g. `just test -k smoke`
test *args:
    uv run pytest {{ args }}

# Run tests with branch coverage
cov *args:
    uv run pytest --cov --cov-report=term-missing {{ args }}

# Run benchmarks through CodSpeed's local runner
bench *args:
    uv run pytest --codspeed {{ args }}

# Run every git hook on every file
hooks:
    uv run prek run --all-files
