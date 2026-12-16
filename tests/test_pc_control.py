import unittest
from unittest.mock import patch
from jarvis import pc_control

class CommandTests(unittest.TestCase):
    def test_supported_commands(self):
        for text, expected in [
            ('Jarvis open downloads folder', ('folder','downloads')),
            ('open youtube', ('site','youtube')),
            ('volume up', ('media','volume up')),
            ('type text Hello', ('type','Hello')),
            ('open file', ('file_picker',None)),
            ('search google for cats & dogs', ('search','cats & dogs')),
        ]:
            with self.subTest(text=text): self.assertEqual(pc_control.parse_command(text), expected)
    def test_injected_command_is_not_executed(self):
        self.assertEqual(pc_control.parse_command('open notepad; delete files'),('unsupported','notepad; delete files'))
        self.assertIsNone(pc_control.parse_command('please explain volume up'))
    def test_search_encodes_query(self):
        with patch.object(pc_control.webbrowser,'open',return_value=True) as browser:
            pc_control.execute(('search','cats & dogs'))
            self.assertTrue(browser.call_args.args[0].endswith('cats+%26+dogs'))

if __name__=='__main__': unittest.main()
