# The box the Engine runs in: the same on your computer and on GitHub.
# Images are pinned to an exact fingerprint (sha), so they can't change without a pull request.
FROM astral/uv:0.11.32@sha256:df4cae8f3a96d175e2e5f992e597550000edbe78fdc2594d5cd8de1a217f504c AS uv

FROM python:3.13-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
COPY --from=uv /uv /usr/local/bin/uv

# The packages live outside /engine, so your own folder can be mounted there without hiding them.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    RUFF_NO_CACHE=true
WORKDIR /engine

# Packages first: Docker repeats this slow step only when the lock file changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY . .
RUN uv sync --locked

# Run as a normal user, not as root.
RUN useradd --create-home engine
USER engine

CMD ["parallex"]
