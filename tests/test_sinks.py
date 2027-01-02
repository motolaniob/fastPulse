from fastpulse.record import record_to_dict
from record_helpers import *
import pytest
from  fastpulse.sinks import BaseSink, StdOutSink, ListSink
import json

def test_base_sink_cant_be_instantiated():
    with pytest.raises(TypeError):
        BaseSink()

def test_subclass_only_emit_can_call_flush_close_twice_and_stats():
    class _DummySink(BaseSink):
        def emit(self, record):
            pass
    sink = _DummySink()
    sink.flush()
    sink.close()
    sink.close()
    assert sink.stats() == {}

def test_one_emit_on_std_out_sink_produces_one_line(capsys):
    sink = StdOutSink()
    record = make_http_record(request_id = "a")
    sink.emit(record)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0]) == record_to_dict(record)

def test_two_emits_on_std_out_sink_produces_two_lines(capsys):
    sink = StdOutSink()
    record = make_http_record(request_id = "a")
    record_two = make_http_record(request_id="b")
    sink.emit(record)
    sink.emit(record_two)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == record_to_dict(record)
    assert json.loads(lines[1]) == record_to_dict(record_two)

def test_non_ascii_path_is_handled_on_std_out_sink(capsys):
    sink = StdOutSink()
    record = make_http_record(path="/café")
    sink.emit(record)
    lines = capsys.readouterr().out.splitlines()
    assert json.loads(lines[0]) == record_to_dict(record)

def test_stdout_sink_stats_are_recorded_correctly(capsys):
    sink = StdOutSink()
    first = make_http_record(request_id="a")
    second = make_http_record(request_id="b")
    assert sink.stats() == {"emitted": 0}
    sink.emit(first)
    assert sink.stats() == {"emitted": 1}
    sink.emit(second)
    assert sink.stats() == {"emitted": 2}

def test_list_sink_records_are_kept_in_order_and_counted_in_stats():
    list_sink = ListSink()
    first = make_http_record(request_id="a")
    second = make_http_record(request_id="b")
    assert list_sink.stats() == {"emitted": 0}
    list_sink.emit(first)
    assert list_sink.stats() == {"emitted": 1}
    list_sink.emit(second)
    assert list_sink.records[0] is first
    assert list_sink.records[1] is second
    assert list_sink.stats() == {"emitted":2}