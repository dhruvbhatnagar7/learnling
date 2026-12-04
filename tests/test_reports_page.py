"""Session reports kept on the stand and shown on the phone page."""

import threading
import urllib.request
from http.server import ThreadingHTTPServer

from learnling.page import make_handler, reports_page
from learnling.reportbook import ReportBook


def _get(handler, path):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_port}{path}") as response:
            return response.status, response.read().decode()
    finally:
        httpd.shutdown()


def test_a_session_shows_its_quick_report_then_its_full_report(tmp_path):
    book = ReportBook(tmp_path)
    sid = book.add_session("Great reading!\n\nFirst read: about 90 words per minute.", full_coming=True)
    html = reports_page(book.sessions())
    assert "90 words per minute" in html
    assert "being worked out" in html and 'http-equiv="refresh"' in html

    book.add_full(sid, "learnling full report\n\nWords to look at:\n- \"cluster\", read as \"clust\"")
    html = reports_page(book.sessions())
    assert "Full report" in html and "&quot;clust&quot;" not in html  # text is escaped for HTML, quotes kept
    assert "clust" in html and "being worked out" not in html and "refresh" not in html


def test_newest_session_first_and_older_ones_under_past_sessions(tmp_path):
    book = ReportBook(tmp_path)
    book.add_session("first session", full_coming=False)
    book.add_session("second session", full_coming=False)
    html = reports_page(book.sessions())
    assert html.index("second session") < html.index("Past sessions") < html.index("first session")


def test_a_failed_full_report_says_so(tmp_path):
    book = ReportBook(tmp_path)
    book.add_full(book.add_session("quick", full_coming=True), None)
    assert "couldn't be made" in reports_page(book.sessions())


def test_report_text_cannot_inject_html(tmp_path):
    book = ReportBook(tmp_path)
    book.add_session("<script>alert(1)</script>", full_coming=False)
    assert "<script>alert" not in reports_page(book.sessions())


def test_the_phone_page_serves_reports_and_links_to_them(tmp_path):
    book = ReportBook(tmp_path / "reports")
    book.add_session("Read for about 1 minute(s), twice.", full_coming=False)
    handler = make_handler(lambda m: "", tmp_path, reports=book)
    status, html = _get(handler, "/reports")
    assert status == 200 and "Read for about 1 minute(s), twice." in html
    assert 'href="/reports"' in _get(handler, "/")[1]


def test_no_reports_link_without_a_report_book(tmp_path):
    handler = make_handler(lambda m: "", tmp_path)
    assert "/reports" not in _get(handler, "/")[1]
    assert "{{REPORTS}}" not in _get(handler, "/")[1]
