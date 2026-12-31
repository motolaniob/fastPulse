from fastapi import FastAPI
import pytest
from http_helpers import *


app = FastAPI()

@app.get("/users/{id}")
async def get_user(id: int):
    return {"user_id": id}


@app.get("/users/{id}/raise")
async def raise_error(id: int):
    raise RuntimeError("Intentional test exception")

def test_verify_route_is_added_when_matched(records):
    result = call(wrap(app),path="/users/42")
    assert records[0].route_template == "/users/{id}"
    assert records[0].path == "/users/42"
    assert result.status == 200

def test_verify_route_template_is_none_on_a_404(records):
    result = call(wrap(app),path="/404")
    assert records[0].route_template is None
    assert result.status == 404

def test_route_template_is_stored_on_a_500(records):
    result = call(wrap(app),path="/users/42/raise")
    assert records[0].route_template == "/users/{id}/raise"
    assert records[0].exception_type == "RuntimeError"
    assert isinstance(result.exception, RuntimeError)
    assert result.status == 500

def test_verify_route_is_none_for_non_fast_api_app(records):
    result = call(wrap(ok_app))
    assert records[0].route_template is None
    assert result.status == 200

