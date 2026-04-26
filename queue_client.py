import redis
from rq import Queue
from dotenv import load_dotenv
import os

load_dotenv()

redis_url=os.getenv("REDIS_URL")

if redis_url:
    redis_connection = redis.from_url(redis_url)
    job_queue = Queue("documents", connection=redis_connection)
else:
    redis_connection = None
    job_queue = None