FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./
COPY index/ ./index/
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} OLLAMA_URL=http://ollama:11434
RUN useradd -r -u 10001 app && chown -R app /srv
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/version',timeout=4).status==200 else 1)"
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
