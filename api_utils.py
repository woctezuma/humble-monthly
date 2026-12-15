"""Utility functions for robust external API calls with retry logic."""

import functools
import time
import logging

logger = logging.getLogger(__name__)


def retry_on_failure(max_retries=3, delay=2, backoff=2, exceptions=(Exception,)):
    """Decorator to retry a function on failure with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts.
        delay: Initial delay in seconds between retries.
        backoff: Multiplier for the delay after each retry.
        exceptions: Tuple of exception types to catch and retry on.

    Returns:
        The decorated function.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_retries + 1} failed for "
                            f"{func.__name__}: {e}. Retrying in {current_delay}s..."
                        )
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        logger.error(
                            f"All {max_retries + 1} attempts failed for {func.__name__}: {e}"
                        )

            # Re-raise the last exception if all retries failed
            raise last_exception

        return wrapper

    return decorator


def safe_api_call(func, *args, default=None, **kwargs):
    """Safely call an API function, returning a default value on failure.

    Args:
        func: The function to call.
        *args: Positional arguments for the function.
        default: Value to return if the call fails.
        **kwargs: Keyword arguments for the function.

    Returns:
        The function result, or the default value on failure.
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.warning(f"API call {func.__name__} failed: {e}. Returning default.")
        return default
