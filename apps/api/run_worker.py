"""
Simple worker script for Windows that processes extraction jobs.
"""
import os
import sys
import time
import redis
from rq import Worker, Queue, Connection

# Set database URL
os.environ['DATABASE_URL'] = 'postgresql://postgres:postgres@localhost:5432/lablens'

# Redis connection
redis_conn = redis.from_url('redis://localhost:6379')

if __name__ == '__main__':
    with Connection(redis_conn):
        worker = Worker(['default'], connection=redis_conn)
        print('Worker started. Listening on queue: default')
        print('Press Ctrl+C to stop')
        worker.work()
