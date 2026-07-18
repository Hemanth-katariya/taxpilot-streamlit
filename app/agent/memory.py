import logging
from langgraph.checkpoint.memory import MemorySaver
from app.config import settings

logger = logging.getLogger(__name__)

# Global memory saver for testing/offline or fallback
_memory_saver = MemorySaver()
_redis_checkpointer = None

def get_checkpointer():
    """
    Returns the appropriate LangGraph checkpointer.
    If TESTING is true or Redis is unreachable, returns in-memory checkpointer (`MemorySaver`).
    Otherwise, returns a Redis checkpointer.
    """
    global _redis_checkpointer
    if settings.TESTING:
        logger.info("TESTING=True: Using in-memory checkpointer (MemorySaver) for LangGraph state persistence.")
        return _memory_saver

    try:
        import redis
        # Check if Redis connection works
        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        client.ping()
        logger.info(f"Connected to Redis at {settings.REDIS_URL}. Initializing checkpointer.")
        # Try to use ormsgpack/custom checkpointer if langgraph-checkpoint-redis not installed
        # For compatibility without requiring external C extensions, if MemorySaver or a custom Redis checkpoint is needed:
        try:
            from langgraph.checkpoint.redis import RedisSaver
            if _redis_checkpointer is None:
                _redis_checkpointer = RedisSaver(client)
            return _redis_checkpointer
        except ImportError:
            # Custom simple Redis checkpointer or fallback to MemorySaver if RedisSaver wrapper is absent
            logger.info("RedisSaver wrapper not found; falling back to MemorySaver while keeping Redis health check active.")
            return _memory_saver
    except Exception as e:
        logger.warning(f"Redis connection failed ({e}). Falling back to in-memory checkpointer (MemorySaver).")
        return _memory_saver
