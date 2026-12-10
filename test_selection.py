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


class SelectionTests(unittest.TestCase):
    def select(self, *titles):
        channel = ET.Element("channel")
        for index, title in enumerate(titles):
            item = ET.SubElement(channel, "item")
            ET.SubElement(item, "title").text = title
            ET.SubElement(item, "link").text = f"https://example.org/{index}"
            # First story wins ties by recency.
            dt = datetime.now(timezone.utc) - timedelta(hours=1, minutes=index)
            ET.SubElement(item, "pubDate").text = format_datetime(dt)
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(bot, "STATE", Path(temp) / "posted.json"), \
                patch.object(bot, "CATEGORY", "it"), \
                patch.object(bot, "get", return_value=ET.tostring(channel)), \
                patch.object(bot, "publish") as send:
            bot.main()
            send.assert_called_once()
            return send.call_args.args[2]

    def test_release_beats_idiom(self):
        for title in ("Вышло обновление Windows", "Вышла новая версия Windows",
                      "Вышел Firefox 145 для Windows", "Обновление Windows вышло из беты"):
            with self.subTest(title=title):
                self.assertEqual(self.select("Эксперимент с Windows и что из этого вышло", title), title)

    def test_failure_is_not_a_release(self):
        neutral = "Устройство для Windows в лаборатории"
        self.assertEqual(self.select(neutral, "Устройство для Windows вышло из строя"), neutral)

    def test_other_event_in_same_title_still_counts(self):
        title = "Что из этого вышло: компания выпустила патч для Windows"
        self.assertEqual(self.select("Наблюдения за Windows", title), title)
