FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY agents/coordinator_langgraph/requirements.txt ./requirements.txt
RUN pip install --root-user-action=ignore -r requirements.txt

COPY agents/coordinator_langgraph ./agents/coordinator_langgraph

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000
CMD ["uvicorn", "agents.coordinator_langgraph.app:app", "--host", "0.0.0.0", "--port", "8000"]
