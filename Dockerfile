FROM python:3.14

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1 

WORKDIR /app
COPY core/requirements.txt /app/


RUN pip3 install -r requirements.txt 

COPY ./core /app/
