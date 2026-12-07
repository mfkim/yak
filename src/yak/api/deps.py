from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Connection

from yak.db import get_engine


def get_conn() -> Iterator[Connection]:
    with get_engine().connect() as conn:
        yield conn


DbConn = Annotated[Connection, Depends(get_conn)]
