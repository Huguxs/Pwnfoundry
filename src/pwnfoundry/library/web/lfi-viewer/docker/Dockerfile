FROM python:3.12-slim
RUN pip install --no-cache-dir "flask==3.1.*" \
 && useradd --system --uid 1000 ctf
WORKDIR /app
COPY app.py /app/app.py
COPY theme.py /app/theme.py
COPY docs/ /app/docs/
COPY --chmod=444 flag.txt /flag.txt
USER ctf
EXPOSE 5000
CMD ["python", "app.py"]
