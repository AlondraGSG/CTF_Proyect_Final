"""Hilos del relay y de los consumidores. Se detienen con el evento compartido."""

import logging
import threading

from medicore_common.broker import consume
from medicore_common.outbox import relay

logger = logging.getLogger("medicore")


def start_relay(factory, url: str, model, stop: threading.Event) -> threading.Thread:
    def loop() -> None:
        while not stop.is_set():
            try:
                with factory() as session:
                    relay(session, url, model)
            except Exception as exc:
                logger.error("outbox %s", exc.__class__.__name__)
                stop.wait(2)

    thread = threading.Thread(target=loop, name="medicore-outbox", daemon=True)
    thread.start()
    return thread


def start_consumer(url: str, queue: str, handler, stop: threading.Event) -> threading.Thread:
    def loop() -> None:
        while not stop.is_set():
            try:
                consume(url, queue, handler, stop)
            except Exception as exc:
                logger.error("consumer %s", exc.__class__.__name__)
                stop.wait(2)

    thread = threading.Thread(target=loop, name=f"medicore-{queue}", daemon=True)
    thread.start()
    return thread
