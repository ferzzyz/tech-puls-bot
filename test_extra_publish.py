import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

with patch.dict(os.environ, TELEGRAM_BOT_TOKEN="offline", TELEGRAM_CHANNEL_ID="offline"):
    import publish as bot


class ExtraRuns(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.state = Path(self.temp) / 'posted.json'
        self.state.write_text('{"posted":["legacy"],"posted_titles":["old-title"]}')
        self.enterContext(patch.object(bot, 'STATE', self.state))
        self.now = datetime(2026, 12, 10, 7, 7, tzinfo=timezone.utc)
        self.clock = self.enterContext(patch.object(bot, 'datetime', wraps=datetime))
        self.sender = self.enterContext(patch.object(bot, 'publish'))

    def check(self, titles, category='extra', minutes_old=5):
        self.clock.now.return_value = self.now
        feed = ET.Element('channel')
        for title in titles:
            item = ET.SubElement(feed, 'item')
            ET.SubElement(item, 'title').text = title
            ET.SubElement(item, 'link').text = 'https://example.org/' + title.split()[-1]
            ET.SubElement(item, 'pubDate').text = format_datetime(self.now - timedelta(minutes=minutes_old))
        with patch.object(bot, 'CATEGORY', category), patch.object(bot, 'get', return_value=ET.tostring(feed)):
            bot.main()

    def test_three_additional_posts_and_date_reset(self):
        self.check(['Компания представила смартфон Alpha'])
        self.check(['Компания представила смартфон Alpha'])
        self.now += timedelta(minutes=30)
        self.check(['Компания выпустила обновление Windows Beta'])
        self.now += timedelta(minutes=30)
        self.check(['Компания представила планшет Gamma'])
        self.assertEqual(self.sender.call_count, 3)
        self.assertEqual([c.args[3] for c in self.sender.call_args_list], ['gadgets', 'it', 'gadgets'])
        self.check(['Компания представила планшет Gamma'], 'gadgets')
        self.assertEqual(self.sender.call_count, 3)
        history = json.loads(self.state.read_text())
        self.assertIn('legacy', history['posted'])
        self.assertIn('old-title', history['posted_titles'])
        self.assertEqual(len(history['extra_state']['posts']), 3)
        self.now += timedelta(days=1)
        self.check(['Компания представила нейросеть Delta'])
        self.assertEqual(self.sender.call_count, 4)

    def test_skip_old_night_non_events_and_seen_runners_up(self):
        self.check(['Компания представила смартфон Old'], minutes_old=120)
        self.check(['Обзор нового смартфона Alpha'])
        self.assertFalse(self.sender.called)
        self.check(['Компания представила смартфон A', 'Компания выпустила планшет B'])
        self.check(['Компания выпустила планшет B'])
        self.assertEqual(self.sender.call_count, 1)
        self.now = self.now.replace(hour=16)
        self.check(['Компания представила смартфон Night'])
        self.assertEqual(self.sender.call_count, 1)

    def test_failure_does_not_save_history(self):
        self.sender.side_effect = RuntimeError('simulated failure')
        with self.assertRaises(RuntimeError):
            self.check(['Компания представила смартфон Retry'])
        self.assertNotIn('extra_state', json.loads(self.state.read_text()))
