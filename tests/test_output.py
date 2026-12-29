# Tests for EventLog: the rows and the exact text of output.csv (contract 12), and the check of the output path.
import os

import pytest

from elevator_sim.formats.output import EventLog, check_output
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


def _symbolic_link(path):
    link = path.with_name("symbolic.csv")
    try:
        link.symlink_to(path)
    except OSError as error:  # Windows allows it only in developer mode or as administrator
        pytest.skip(f"no symbolic links here: {error}")
    return link


def _hard_link(path):
    os.link(path, path.with_name("hard.csv"))
    return path.with_name("hard.csv")


def _upper_case(path):
    upper = path.with_name(path.name.upper())
    if not upper.exists():
        pytest.skip("upper and lower case are different files here")
    return upper


@pytest.mark.parametrize(
    "other_name",
    [
        pytest.param(lambda path: path, id="same path"),
        pytest.param(lambda path: path.name, id="relative"),
        pytest.param(lambda path: path.parent / "folder" / ".." / path.name, id="with dots"),
        pytest.param(_upper_case, id="upper case"),
        pytest.param(_symbolic_link, id="symbolic link"),
        pytest.param(_hard_link, id="hard link"),
    ],
)
def test_output_is_an_input(tmp_path, monkeypatch, other_name):
    """TC-49: the same file is found under any name, and it stays as it was."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "folder").mkdir()
    first, path = tmp_path / "first.json", tmp_path / "input.csv"
    first.write_text("{}", encoding="utf-8")
    path.write_text("my data", encoding="utf-8")
    with pytest.raises(ValueError, match="is also an input file"):
        check_output(other_name(path), first, path)
    assert path.read_text(encoding="utf-8") == "my data"


def test_output_cannot_be_written(tmp_path):
    """TC-49: a folder, and a path under a file."""
    (tmp_path / "file").write_text("", encoding="utf-8")
    for path in (tmp_path, tmp_path / "file" / "output.csv"):
        with pytest.raises(OSError):
            check_output(path)


def test_check_output_changes_nothing(tmp_path):
    """TC-49: an old output keeps its content, and a new one is not created yet."""
    old, new = tmp_path / "old.csv", tmp_path / "new folder" / "new.csv"
    old.write_text("old run", encoding="utf-8")
    check_output(old)
    check_output(new)
    assert old.read_text(encoding="utf-8") == "old run"
    assert not new.exists()
