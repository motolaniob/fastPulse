from http_helpers import call, wrap, ok_app

def test_ok_app(records):
    result = call(wrap(ok_app))
    assert result.status == 200
    assert result.body == b"hello"
    assert len(records) == 1