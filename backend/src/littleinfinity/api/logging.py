"""Suppress query-string leakage in Uvicorn's standard access record format."""
import logging


class PrivateAccessFilter(logging.Filter):
    def filter(self,record: logging.LogRecord) -> bool:
        args=record.args
        if not isinstance(args,tuple) or len(args)!=5 or not isinstance(args[2],str):
            return False
        record.args=(args[0],args[1],args[2].split('?',1)[0],args[3],args[4])
        return True


def protect_access_logs() -> None:
    logger=logging.getLogger("uvicorn.access")
    if not any(isinstance(f,PrivateAccessFilter) for f in logger.filters):
        logger.addFilter(PrivateAccessFilter())
