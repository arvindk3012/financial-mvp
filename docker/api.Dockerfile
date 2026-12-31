FROM python:3.12-slim
WORKDIR /srv
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-api.txt
COPY api ./api
COPY services ./services
COPY database ./database
COPY utils ./utils
COPY samples ./samples
COPY tests ./tests
COPY app.py ./
USER 10001
CMD ["python","-m","uvicorn","api.main:app","--host","0.0.0.0","--port","8000"]
