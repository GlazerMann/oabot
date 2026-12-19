import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


class BotBatchEditTests(unittest.TestCase):
    def setUp(self):
        # Do not load the production Flask config or log into Wikipedia.
        app = types.ModuleType('app')
        app.main = Mock()
        app.os = os
        app.to_cache_name = lambda name: name + '.json'
        app.edit_wiki_page = Mock()
        app.main.get_page_over_api.return_value = 'original'
        wiki = types.ModuleType('pywikibot')
        wiki.exceptions = types.ModuleType('pywikibot.exceptions')
        spec = importlib.util.spec_from_file_location(
            'bot_under_test', Path(__file__).resolve().parents[1] / 'bot.py')
        self.bot = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {
            'app': app, 'pywikibot': wiki,
            'pywikibot.exceptions': wiki.exceptions,
        }):
            spec.loader.exec_module(self.bot)

    def test_success_followed_by_stale_citation_is_saved(self):
        with patch.object(self.bot, 'make_new_wikicode_for_bot') as edit, \
             patch.object(self.bot.os.path, 'isfile', return_value=False):
            edit.side_effect = [('updated', True), ('updated', False)]
            self.assertTrue(self.bot.perform_bot_edit(
                'Example', 'summary', {'first': 'x=1', 'stale': 'x=2'},
                access_token='token'))
            self.bot.edit_wiki_page.assert_called_once_with(
                'Example', 'updated', 'token', 'summary', bot='yes')

    def test_all_stale_citations_are_not_saved(self):
        with patch.object(self.bot, 'make_new_wikicode_for_bot',
                          return_value=('original', False)):
            self.assertFalse(self.bot.perform_bot_edit(
                'Example', 'summary', {'stale': 'x=2'}))
            self.bot.edit_wiki_page.assert_not_called()

    def test_empty_batch(self):
        self.assertFalse(self.bot.perform_bot_edit('Example', 'summary', {}))
        self.bot.main.get_page_over_api.assert_not_called()
        self.bot.edit_wiki_page.assert_not_called()
