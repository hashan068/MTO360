import pytest
from fastapi import HTTPException, Response

from app.api.concurrency import parse_if_match, set_etag


def test_strong_numeric_etag_contract():
    assert parse_if_match('"42"') == 42
    response = Response()
    set_etag(response, 43)
    assert response.headers["etag"] == '"43"'


@pytest.mark.parametrize("value", ["42", 'W/"42"', '"0"', '"abc"', "*"])
def test_rejects_ambiguous_or_weak_etags(value):
    with pytest.raises(HTTPException) as exc:
        parse_if_match(value)
    assert exc.value.status_code == 400
