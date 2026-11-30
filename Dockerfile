FROM python:3.14-slim-trixie

WORKDIR /env/orcha_ui

RUN apt update -y && apt install -y gcc curl unzip && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY / /env/orcha_ui

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/env

# Prod mode serves the UI and the backend from one server, so both ports must match.
ENV REFLEX_FRONTEND_PORT=3000
ENV REFLEX_BACKEND_PORT=3000
# The app connects to the database on import, so workers must not be forked from
# the parent: a restarted worker would reuse its stale connections.
ENV REFLEX_BACKEND_START_METHOD=spawn

EXPOSE 3000

CMD ["reflex", "run", "--env", "prod", "--backend-host", "0.0.0.0"]