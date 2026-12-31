import pytest
from http_helpers import *
from fastpulse.context import  pulse_request_context
import asyncio

def test_context_var_is_visible_in_app(records):
    sink = []
    call(wrap(context_probe(sink)))
    assert len(records) == 1
    assert sink == [records[0].request_id]

def test_context_var_resets_after_request():
    async def scenario():
        await acall(wrap(ok_app))
        with pytest.raises(LookupError):
            pulse_request_context.get()
    asyncio.run(scenario())

def test_that_two_concurrent_requests_have_separate_context_vars(records):
    sink = []
    async def scenario():
        await asyncio.gather(acall(wrap(context_probe(sink,0.05))),acall(wrap(context_probe(sink, 0.01))))
    asyncio.run(scenario())
    assert len(set(sink)) == 2
    assert set(sink) == {r.request_id for r in records}

