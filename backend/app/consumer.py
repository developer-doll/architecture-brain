"""Kafka repo.changed -> Celery. Commit the offset only after the task is queued."""
import json
import logging

from confluent_kafka import Consumer

from .config import KAFKA_BOOTSTRAP
from .tasks import index_repo

log = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    consumer = Consumer({
        "bootstrap.servers": KAFKA_BOOTSTRAP,
        "group.id": "indexer",
        "enable.auto.commit": False,
        "auto.offset.reset": "earliest",
    })
    consumer.subscribe(["repo.changed"])
    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                log.error("kafka: %s", msg.error())
                continue
            try:
                event = json.loads(msg.value())
                repo, commit = event["repo"], event["commit"]
            except (ValueError, KeyError, TypeError):
                log.warning("skipping bad message at offset %s", msg.offset())
            else:
                index_repo.delay(repo, commit)
            consumer.commit(msg, asynchronous=False)
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
