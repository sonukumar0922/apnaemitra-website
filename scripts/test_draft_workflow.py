import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import os
from auto_content import main
class DraftTests(unittest.TestCase):
    def test_all_sources_fail(self):
        with tempfile.TemporaryDirectory() as tmp,patch('sys.argv',['auto_content.py']),patch('auto_content.collect',return_value=([],0,8)),patch('auto_content.insert') as w:
            old=os.getcwd()
            try:
                os.chdir(tmp)
                self.assertEqual(main(),1)
                self.assertTrue(Path('preview.json').exists())
                w.assert_not_called()
            finally: os.chdir(old)
    def test_preview_no_write(self):
        with tempfile.TemporaryDirectory() as tmp,patch('sys.argv',['auto_content.py']),patch('auto_content.collect',return_value=([{'status':'draft'}],1,0)),patch('auto_content.insert') as w:
            old=os.getcwd()
            try:
                os.chdir(tmp)
                self.assertEqual(main(),0)
                w.assert_not_called()
            finally: os.chdir(old)
