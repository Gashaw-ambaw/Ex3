# Tests for Metrics: values by hand, repeated requests, input that cannot be summarized, and the printed text.
from pathlib import Path

import pytest

from elevator_sim.metrics import format_summary, main, summarize, total_times

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "request_id,time_s,src,dst,elevator_id,event,floor\n"
REQUESTS = "request_id,time_s,src,dst\n"

# R1: wait 2, ride 10, total 12. R2: wait 6.5, ride 20, total 26.5.
TWO_PASSENGERS = """R1,1.00,0,5,E1,ASSIGN,0
R1,3.00,0,5,E1,PICKUP,0
R2,4.00,7,0,E2,ASSIGN,7
R2,10.50,7,0,E2,PICKUP,7
R1,13.00,0,5,E1,DROPOFF,5
R2,30.50,7,0,E2,DROPOFF,0
"""


@pytest.fixture
def files(tmp_path):
    """Write the two files from their rows and return the paths, in the order of `summarize`."""

    def write(output_rows, *ids):
        output, requests = tmp_path / "output.csv", tmp_path / "requests.csv"
        output.write_text(OUTPUT + output_rows, encoding="utf-8")
        requests.write_text(REQUESTS + "".join(f"{i},0.00,0,5\n" for i in ids), encoding="utf-8")
        return output, requests

    return write


def test_summarize(files):
    """TC-24: plain data, with the values computed by hand."""
    assert summarize(*files(TWO_PASSENGERS, "R1", "R2")) == {
        "passengers": 2,
        "sum_total_s": 38.5,
        "mean_total_s": 19.25,
        "max_total_s": 26.5,
        "mean_wait_s": 4.25,
        "max_wait_s": 6.5,
        "mean_ride_s": 15.0,
        "retries": 0,
        "served": {"E1": 1, "E2": 1},
    }


def test_repeated_request(files):
    """TC-25: R5 and R5-2 are one passenger, from the first ASSIGN to the last DROPOFF. E2 served them."""
    rows = """R5,0.00,0,5,E1,ASSIGN,0
R5-2,8.00,0,5,E2,ASSIGN,0
R5-2,11.00,0,5,E2,PICKUP,0
R5-2,21.00,0,5,E2,DROPOFF,5
"""
    summary = summarize(*files(rows, "R5"))
    assert (summary["passengers"], summary["retries"], summary["served"]) == (1, 1, {"E1": 0, "E2": 1})
    assert (summary["sum_total_s"], summary["mean_wait_s"], summary["mean_ride_s"]) == (21.0, 11.0, 10.0)


def test_total_times(files):
    """One value for each passenger. A passenger who had to call again counts once, from the first call."""
    rows = TWO_PASSENGERS + """R5,40.00,0,5,E1,ASSIGN,0
R5-2,48.00,0,5,E2,ASSIGN,0
R5-2,51.00,0,5,E2,PICKUP,0
R5-2,61.00,0,5,E2,DROPOFF,5
"""
    assert total_times(*files(rows, "R1", "R2", "R5")) == {"R1": 12.0, "R2": 26.5, "R5": 21.0}


def test_input_id_that_looks_like_a_retry(files):
    """R2-2 is in requests.csv, so it is a passenger of its own."""
    summary = summarize(*files(TWO_PASSENGERS.replace("R1,", "R2-2,"), "R2", "R2-2"))
    assert (summary["passengers"], summary["retries"], summary["sum_total_s"]) == (2, 0, 38.5)


@pytest.mark.parametrize(
    "rows, ids, message",
    [
        pytest.param(TWO_PASSENGERS.replace("R2,30.50,7,0,E2,DROPOFF,0\n", ""), ["R1", "R2"], "R2.*DROPOFF", id="no DROPOFF"),
        pytest.param(TWO_PASSENGERS.replace("R2,10.50,7,0,E2,PICKUP,7\n", ""), ["R1", "R2"], "R2.*PICKUP", id="no PICKUP"),
        pytest.param(TWO_PASSENGERS, ["R1", "R2", "R3"], "R3.*ASSIGN", id="passenger not in the output"),
        pytest.param(TWO_PASSENGERS, ["R1"], "line 4.*R2", id="unknown id in the output"),
        pytest.param(TWO_PASSENGERS.replace("10.50", "soon"), ["R1", "R2"], "line 5.*soon", id="time is not a number"),
        pytest.param(TWO_PASSENGERS + "R1,40.00\n", ["R1", "R2"], "line 8", id="short row"),
    ],
)
def test_no_summary_of_a_bad_file(files, rows, ids, message):
    with pytest.raises(ValueError, match=message):
        summarize(*files(rows, *ids))


def test_blank_lines_at_the_end(files):
    """Lines with only spaces or tabs after the last row are skipped."""
    expected = summarize(*files(TWO_PASSENGERS, "R1", "R2"))
    output, requests = files(TWO_PASSENGERS + "  \n\t\n\n ", "R1", "R2")
    requests.write_text(requests.read_text(encoding="utf-8") + "   \n", encoding="utf-8")
    assert summarize(output, requests) == expected


def test_blank_line_between_rows(files):
    """A line of spaces is skipped only at the end of the file."""
    with pytest.raises(ValueError, match="line 2: expected 7 fields, found 1"):
        summarize(*files("  \n" + TWO_PASSENGERS, "R1", "R2"))


def test_wrong_header(files):
    output, requests = files(TWO_PASSENGERS, "R1", "R2")
    with pytest.raises(ValueError, match="requests.csv.*header"):
        summarize(requests, requests)
    with pytest.raises(ValueError, match="output.csv.*header"):
        summarize(output, output)


def test_no_passengers(files):
    summary = summarize(*files(""))
    assert (summary["passengers"], summary["sum_total_s"], summary["mean_wait_s"]) == (0, 0, None)
    assert "-" in format_summary(summary)


def test_command_line(files, capsys):
    output, requests = files(TWO_PASSENGERS, "R1", "R2")
    main(["--output", str(output), "--requests", str(requests)])
    printed = capsys.readouterr().out
    assert printed == format_summary(summarize(output, requests)) + "\n"
    for text in ("38.50", "19.25", "26.50", "4.25", "6.50", "15.00", "E1 1, E2 1"):
        assert text in printed
    with pytest.raises(SystemExit, match="error: "):
        main(["--output", str(output), "--requests", str(output)])


def test_baseline():
    """The saved run of the sample file gives the numbers of results.md."""
    summary = summarize(ROOT / "data/baseline/nearest_sample_output.csv", ROOT / "data/requests_sample.csv")
    rounded = [round(summary[key], 2) for key in ("sum_total_s", "mean_wait_s", "max_wait_s")]
    assert rounded == [288.11, 32.23, 70.41]


def test_unclosed_quote_in_a_large_file(files):
    output, requests = files('"' + TWO_PASSENGERS * 1000, "R1", "R2")
    with pytest.raises(ValueError, match="output.csv: not a valid CSV file"):
        summarize(output, requests)
