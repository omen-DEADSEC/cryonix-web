FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Run as a normal user, never as root
# Security fixes for the base system (Debian) released after the base image was built
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid 10001 app && useradd --create-home --uid 10001 --gid 10001 app

WORKDIR /app

# requirements.txt for production, requirements-dev.txt for local work and CI tests
ARG REQUIREMENTS=requirements.txt
COPY requirements.txt requirements-dev.txt ./
RUN pip install --upgrade pip setuptools && pip install -r ${REQUIREMENTS}

COPY --chown=app:app . .

USER 10001:10001

EXPOSE 8001

ENV UVICORN_WORKERS=1

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers ${UVICORN_WORKERS} --proxy-headers"]
