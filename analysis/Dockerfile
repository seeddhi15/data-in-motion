FROM eclipse-temurin:8-jre
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-pip curl \
    && rm -rf /var/lib/apt/lists/*
ARG PIG_VERSION=0.17.0
RUN curl -fsSL https://archive.apache.org/dist/pig/pig-${PIG_VERSION}/pig-${PIG_VERSION}.tar.gz \
    | tar -xz -C /opt && ln -s /opt/pig-${PIG_VERSION} /opt/pig
ENV PIG_HOME=/opt/pig PATH=/opt/pig/bin:$PATH
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --break-system-packages --no-cache-dir -r requirements.txt
COPY main.py .
COPY pig ./pig
EXPOSE 8001
CMD ["python3", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
