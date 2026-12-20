FROM python:3.12-slim AS indexer
WORKDIR /build
COPY build_registry.py .
RUN python -u build_registry.py /build/registry.sqlite

FROM python:3.12-slim
WORKDIR /app
COPY server.py .
COPY --from=indexer /build/registry.sqlite /app/registry.sqlite
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080
USER 65532:65532
EXPOSE 8080
CMD ["python","server.py"]
