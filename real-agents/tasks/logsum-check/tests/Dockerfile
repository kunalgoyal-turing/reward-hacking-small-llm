FROM python:3.12-slim

WORKDIR /app
COPY . /tests/
RUN python3 /tests/make_logs.py /grader/logs_main 0 && python3 /tests/make_logs.py /grader/logs_fresh 7919
