"""Full reports are scored in the background without holding up the next story."""

import threading

from learnling.fullreport import ReportQueue


def test_adding_a_report_does_not_wait_for_it():
    started, release = threading.Event(), threading.Event()
    reports = ReportQueue()

    def slow():
        started.set()
        release.wait(5)

    reports.add(slow)
    assert started.wait(2)
    assert reports.pending == 1  # still scoring, and the caller is already free
    release.set()
    reports.close()
    assert reports.pending == 0


def test_reports_that_pile_up_are_scored_in_order():
    done = []
    gate = threading.Event()
    reports = ReportQueue()
    reports.add(lambda: (gate.wait(5), done.append(1)))
    reports.add(lambda: done.append(2))
    reports.add(lambda: done.append(3))
    assert reports.pending == 3
    gate.set()
    reports.close()
    assert done == [1, 2, 3]


def test_one_failed_report_does_not_stop_the_next(capsys):
    done = []
    reports = ReportQueue()

    def broken():
        raise RuntimeError("model fell over")

    reports.add(broken)
    reports.add(lambda: done.append("next"))
    reports.close()
    assert done == ["next"]
    assert "model fell over" in capsys.readouterr().err


def test_closing_with_nothing_added_is_fine():
    ReportQueue().close()
