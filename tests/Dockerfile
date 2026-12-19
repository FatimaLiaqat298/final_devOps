FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
RUN pip install --no-cache-dir selenium pytest
COPY test_todo.py .

CMD ["pytest", "-v", "test_todo.py"]
