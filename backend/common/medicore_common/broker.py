"""Exchange medicore.events, reintentos acotados y dead-letter."""

import json
from collections.abc import Callable

import pika

EXCHANGE = "medicore.events"
DEAD_EXCHANGE = "medicore.events.dlx"
MAX_ATTEMPTS = 3

BINDINGS = {
    "notifications.events": ("patient.*", "appointment.*", "medical_record.*"),
    "records.access": ("appointment.confirmed", "appointment.completed"),
    "appointments.directory": ("patient.created", "patient.updated"),
}


def connect(url: str) -> pika.BlockingConnection:
    parameters = pika.URLParameters(url)
    parameters.socket_timeout = 3
    parameters.blocked_connection_timeout = 3
    parameters.connection_attempts = 2
    return pika.BlockingConnection(parameters)


def declare(channel: pika.adapters.blocking_connection.BlockingChannel) -> None:
    channel.exchange_declare(EXCHANGE, exchange_type="topic", durable=True)
    channel.exchange_declare(DEAD_EXCHANGE, exchange_type="direct", durable=True)
    for queue, keys in BINDINGS.items():
        channel.queue_declare(queue, durable=True)
        for key in keys:
            channel.queue_bind(queue, EXCHANGE, routing_key=key)
        dead = f"{queue}.dlq"
        channel.queue_declare(dead, durable=True)
        channel.queue_bind(dead, DEAD_EXCHANGE, routing_key=dead)


def publish(url: str, event_type: str, body: str) -> None:
    connection = connect(url)
    try:
        channel = connection.channel()
        declare(channel)
        channel.basic_publish(
            EXCHANGE,
            event_type,
            body.encode(),
            pika.BasicProperties(content_type="application/json", delivery_mode=2),
        )
    finally:
        connection.close()


def pull(url: str, queue: str) -> dict[str, object] | None:
    connection = connect(url)
    try:
        channel = connection.channel()
        declare(channel)
        message = channel.basic_get(queue, auto_ack=False)
        if message[0] is None or message[2] is None:
            return None
        method, properties, body = message
        try:
            payload = json.loads(body.decode())
            if not isinstance(payload, dict):
                raise ValueError("El mensaje no es un objeto.")
        except (UnicodeError, json.JSONDecodeError, ValueError):
            _fail(channel, method, properties, body, queue)
            return None
        channel.basic_ack(method.delivery_tag)
        return payload
    finally:
        connection.close()


def consume(url: str, queue: str, handler: Callable[[dict[str, object]], None], stop) -> None:
    connection = connect(url)
    channel = connection.channel()
    declare(channel)
    while not stop.is_set():
        message = channel.basic_get(queue, auto_ack=False)
        if message[0] is None or message[2] is None:
            connection.sleep(1)
            continue
        method, properties, body = message
        try:
            payload = json.loads(body.decode())
            if not isinstance(payload, dict):
                raise ValueError("El mensaje no es un objeto.")
            handler(payload)
            channel.basic_ack(method.delivery_tag)
        except Exception:
            _fail(channel, method, properties, body, queue)
    connection.close()


def _attempts(properties: pika.BasicProperties | None) -> int:
    headers = {} if properties is None or properties.headers is None else properties.headers
    raw = headers.get("x-medicore-attempts", 0)
    return int(raw)


def _fail(channel, method, properties, body: bytes, queue: str) -> None:
    attempt = _attempts(properties) + 1
    dead = f"{queue}.dlq"
    if attempt >= MAX_ATTEMPTS:
        channel.basic_publish(
            DEAD_EXCHANGE,
            dead,
            body,
            pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                headers={"x-medicore-attempts": attempt},
            ),
        )
    else:
        channel.basic_publish(
            "",
            queue,
            body,
            pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                headers={"x-medicore-attempts": attempt},
            ),
        )
    channel.basic_ack(method.delivery_tag)
