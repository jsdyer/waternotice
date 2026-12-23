from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bc_events


class HistoricalEventsTests(unittest.TestCase):
    def setUp(self):
        self.suggestions = []
        self.html = bc_events.render(self.suggestions)
        self.articles = dict(re.findall(r'<article class="bc-event" id="([^"]+)">(.*?)</article>',
                                        self.html, re.S))

    def test_linked_searchable_history(self):
        self.assertIn('<section id="bc-events">', self.html)
        self.assertRegex(self.html, r'<label id="event-tools" hidden>.*id="event-filter".*</label>\s*<span id="event-count" role="status">')
        self.assertEqual(len(self.articles), 17)
        self.assertEqual(len(self.suggestions), 8)
        self.assertEqual(len({s[2] for s in self.suggestions}), 8)
        for slug, (name, region, events) in bc_events.SYSTEMS.items():
            for event in events:
                key = f'event-{slug}-{event.start}'
                article = self.articles[key]
                self.assertIn(f'href="#{key}"', article)
                self.assertIn(name, article)
                self.assertIn(region, article)
                self.assertIn('href="https://', article)
                self.assertIn(f'datetime="{event.end}"', article)
            latest = max(e.start for e in events)
            self.assertIn(f'british-columbia/#event-{slug}-{latest}', [s[2] for s in self.suggestions])

    def test_episode_changes_and_ranges(self):
        self.assertIn('26 days elapsed', self.articles['event-hemlock-valley-2026-03-14'])
        sumas = self.articles['event-sumas-prairie-2021-11-18']
        for phrase in ['do not use', 'November 24', 'December 9', '2021-12-20']:
            self.assertIn(phrase, sumas)
        rupert = self.articles['event-prince-rupert-2023-10-18']
        self.assertIn('November 8', rupert)
        self.assertIn('water quality advisory', rupert)
        self.assertIn('2023-12-18', rupert)
        self.assertEqual(self.html.count('id="event-prince-rupert-2024-11-24"'), 1)
        article = self.articles['event-prince-rupert-2024-09-10']
        self.assertIn('Reported end', article)
        self.assertNotIn('Lifted <time', article)
        for start in ['2024-07-19', '2024-10-26']:
            self.assertIn('City lift notice', self.articles['event-prince-rupert-' + start])

    def test_reject_duplicate_reversed_or_unsourced_episodes(self):
        original = bc_events.SYSTEMS['eastbourne'][2][0]
        for events in ([original, original], [original._replace(end='2025-01-01')],
                       [original._replace(sources=())]):
            with patch.dict(bc_events.SYSTEMS, {'test': ('Test', 'Region', events)}, clear=True):
                with self.assertRaises(ValueError):
                    bc_events.render([])
