FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends iputils-ping \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir "flask==3.1.*" \
 && useradd --system --uid 1000 ctf
WORKDIR /app
COPY app.py /app/app.py
COPY theme.py /app/theme.py
COPY --chmod=444 flag.txt /flag.txt
USER ctf
EXPOSE 5000
CMD ["python", "app.py"]
