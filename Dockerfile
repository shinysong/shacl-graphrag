# Local Linux demo only. Optional paid/native ontology services are not bundled.
FROM ghcr.io/astral-sh/uv:0.13.0 AS uv
FROM python:3.12.12-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    FACTORY_LAB_PORT=9261
COPY pyproject.toml uv.lock README.md LICENSE THIRD_PARTY_NOTICES.md ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

# .dockerignore admits only these public code and fixture directories.
COPY apps/factory_lab/ ./apps/factory_lab/
COPY experiments/factory_complexity/ ./experiments/factory_complexity/
COPY experiments/query_contracts/ ./experiments/query_contracts/
COPY examples/factory_lab/ ./examples/factory_lab/
COPY examples/commerce_lab/ ./examples/commerce_lab/
COPY examples/data_preparation/ ./examples/data_preparation/
COPY research/virtual-factory-llm-1/policy.json ./research/virtual-factory-llm-1/policy.json
RUN groupadd --gid 10001 factory && useradd --uid 10001 --gid factory --no-create-home factory \
    && mkdir -p /var/lib/factory-lab/runtime /var/lib/factory-lab/registry \
    && chown -R factory:factory /var/lib/factory-lab
USER 10001:10001
# The existing CLI handles KeyboardInterrupt and closes its stores/server.
STOPSIGNAL SIGINT
VOLUME ["/var/lib/factory-lab"]
HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import json,os,urllib.request; c=json.load(urllib.request.urlopen('http://127.0.0.1:'+os.environ['FACTORY_LAB_PORT']+'/api/config',timeout=3)); assert c['live_enabled'] is False"
CMD ["sh", "-c", "exec python -m apps.factory_lab.public_server --port \"$FACTORY_LAB_PORT\" --data-dir /var/lib/factory-lab/runtime --workspace-database-registry /var/lib/factory-lab/registry"]
