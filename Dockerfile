FROM python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f AS dependencies
WORKDIR /build
COPY requirements.lock .
RUN python -m pip install --no-cache-dir --require-hashes --prefix=/install -r requirements.lock

FROM python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f
COPY --from=dependencies /install /usr/local
RUN useradd --uid 10001 --create-home scientist && mkdir -p /lab/data/raw /lab/artifacts /tmp/matplotlib && chown -R scientist:scientist /lab /tmp/matplotlib
WORKDIR /lab
ENV PYTHONPATH=/lab/src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR=/tmp/matplotlib PYTHONUNBUFFERED=1
COPY --chown=scientist:scientist src src
COPY --chown=scientist:scientist tests tests
COPY --chown=scientist:scientist docs docs
COPY --chown=scientist:scientist data/sources.json data/sources.json
COPY --chown=scientist:scientist pyproject.toml requirements.lock ./
USER scientist
CMD ["python", "-m", "transferlab", "run", "--output", "artifacts/run"]
