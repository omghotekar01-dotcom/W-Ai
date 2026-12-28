FROM python:3.12-slim

WORKDIR /app
RUN addgroup --system wai && adduser --system --ingroup wai wai
COPY services/api/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services/api /app
RUN mkdir -p /data && chown -R wai:wai /data /app
USER wai
ENV WAI_DB_PATH=/data/w_ai.db
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').status)"
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
