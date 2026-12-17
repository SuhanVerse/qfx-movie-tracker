"""Offline desktop watch tests, with no display or browser required."""
from datetime import datetime, timedelta
import threading
import unittest
from unittest.mock import Mock, patch

import desktop
import qfx
from test_qfx import MOVIE, SHOW


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.guest = Mock()
        self.stop = threading.Event()
        self.events = []
        self.show = SHOW | {"ss_start_date_time": int((datetime.now(qfx.NEPAL)
                                                      + timedelta(hours=1)).timestamp())}

    def run_watch(self, movie=MOVIE, watch=True, venue=""):
        desktop.track(self.guest, movie, MOVIE.title, venue, None, watch, self.stop,
                      lambda kind, data: self.events.append((kind, data)))

    def test_check_once(self):
        self.guest.rows.return_value = [self.show]
        self.run_watch(watch=False)
        self.assertEqual(self.events[0][0], "found")
        self.assertEqual(self.events[0][1][0].url, MOVIE.url)
        self.guest.rows.assert_called_once_with("movie-shows/9")

    def test_venue_filter(self):
        self.guest.rows.return_value = [self.show]
        self.run_watch(watch=False, venue="Example Cinema")
        self.assertEqual(self.events[0][0], "empty")

    def test_stop_while_fetching(self):
        def cancel(_):
            self.stop.set()
            return [self.show]
        self.guest.rows.side_effect = cancel
        self.run_watch()
        self.assertEqual(self.events, [])

    def test_wait_then_open(self):
        with patch("desktop.qfx.catalogue", side_effect=[[], [MOVIE]]), patch.object(self.stop, "wait") as wait:
            self.guest.rows.side_effect = [[], [self.show]]
            self.run_watch(movie=None)
            self.assertEqual([e[0] for e in self.events], ["waiting", "waiting", "found"])
            self.assertEqual([a.args[0] for a in wait.call_args_list], [300, 60])

    def test_stop_while_waiting(self):
        self.guest.rows.return_value = []
        with patch.object(self.stop, "wait", side_effect=lambda _: self.stop.set()):
            self.run_watch()
        self.assertEqual(len(self.events), 1)
        self.assertEqual(self.guest.rows.call_count, 1)
