from abc import abstractmethod, ABC
import json
from fastpulse.record import record_to_dict

class BaseSink(ABC):
    """ Base sink.
    Emit must be fast and non-blocking plus it should not raise on a valid record.
    Flush returns once earlier records are handled.
    Close flushes and releases resources
    Stats gives a plain dict of numbers"""

    @abstractmethod
    def emit(self, record):
        pass

    def flush(self):
        pass

    def close(self):
        pass

    def stats(self):
        return {}

class StdOutSink(BaseSink):

    def __init__(self):
        self.emitted_records = 0

    def emit(self, record):
        data = record_to_dict(record)
        line = json.dumps(data)
        print(line, flush=True)
        self.emitted_records += 1

    def stats(self):
        return {"emitted": self.emitted_records}

class ListSink(BaseSink):

    def __init__(self):
        self.records = []

    def emit(self, record):
        self.records.append(record)

    def stats(self):
        return {"emitted": len(self.records)}

