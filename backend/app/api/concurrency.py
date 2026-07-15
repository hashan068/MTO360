"""HTTP optimistic-concurrency helpers for versioned ERP records."""

import re

from fastapi import HTTPException, Response, status

_ETAG = re.compile(r'^"(?P<version>[1-9][0-9]*)"$')


def parse_if_match(value: str) -> int:
    """Parse the strong numeric ETag contract used by row-versioned records."""
    match = _ETAG.fullmatch(value.strip())
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='If-Match must be a strong numeric ETag such as "3"',
        )
    return int(match.group("version"))


def set_etag(response: Response, row_version: int) -> None:
    response.headers["ETag"] = f'"{row_version}"'
