FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG GIT_SHA=dev
ARG BUILD_DATE=
ARG APP_VERSION=
ENV DATA_DIR=/data GIT_SHA=$GIT_SHA BUILD_DATE=$BUILD_DATE APP_VERSION=$APP_VERSION
VOLUME /data
EXPOSE 5000
CMD ["gunicorn", "--preload", "--timeout", "90", "-b", "0.0.0.0:5000", "-w", "2", "wsgi:app"]
