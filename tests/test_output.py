# Tests for EventLog: the rows and the exact text of output.csv (contract 12).
import pytest

from elevator_sim.formats.output import EventLog
from elevator_sim.model.request import Request

REQUEST = Request("R1", 3.1, 0, 7)


def test_write_csv_like_the_contract_example(tmp_path):
    log = EventLog()
    log.add("ASSIGN", REQUEST, "E1", 0, 3.1)
    log.add("PICKUP", REQUEST, "E1", 0, 5.1)
    log.add("DROPOFF", REQUEST, "E1", 7, 22.216666)
    path = tmp_path / "new folder" / "output.csv"  # the folder is created
    log.write_csv(path)
    assert path.read_bytes() == (
        b"request_id,time_s,src,dst,elevator_id,event,floor\n"
        b"R1,3.10,0,7,E1,ASSIGN,0\n"
        b"R1,5.10,0,7,E1,PICKUP,0\n"
        b"R1,22.22,0,7,E1,DROPOFF,7\n"
    )


def test_empty_log_writes_the_header(tmp_path):
    EventLog().write_csv(tmp_path / "output.csv")
    assert (tmp_path / "output.csv").read_bytes() == b"request_id,time_s,src,dst,elevator_id,event,floor\n"


def test_unknown_event_is_rejected():
    with pytest.raises(ValueError, match="unknown event 'LEAVE'"):
        EventLog().add("LEAVE", REQUEST, "E1", 0, 1.0)
