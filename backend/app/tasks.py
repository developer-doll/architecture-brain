import logging

from celery import Celery

from .config import REDIS_URL

celery = Celery("brain", broker=REDIS_URL)
celery.conf.update(task_acks_late=True, worker_prefetch_multiplier=1)
log = logging.getLogger(__name__)


@celery.task(name="index_repo", autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=5)
def index_repo(repo: str, commit: str) -> None:
    log.info("received %s@%s (parsers arrive on Day 4)", repo, commit)
