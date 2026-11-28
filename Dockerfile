FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt requirements-sbert.txt ./
RUN pip install --no-cache-dir -r requirements.txt
ARG INSTALL_SBERT=0
# because i dont have enough storage - so i change this for the cpu only 
# uncomment this line and if u have enough storage 
# RUN if [ "$INSTALL_SBERT" = "1" ]; then pip install --no-cache-dir -r requirements-sbert.txt; fi

# also uncomment the blow section beofre the COPY part 
RUN if [ "$INSTALL_SBERT" = "1" ]; then \
    pip install --no-cache-dir \
        --index-url https://download.pytorch.org/whl/cpu \
        torch && \
    pip install --no-cache-dir \
        -r requirements-sbert.txt; \
    fi

COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY static/ ./static/
COPY data/ ./data/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
