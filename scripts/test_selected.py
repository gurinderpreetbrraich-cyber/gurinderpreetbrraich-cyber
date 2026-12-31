"""Run with python3 scripts/test_selected.py from the repository root."""
import unittest
from unittest.mock import patch
from selected import OWNER, selected


def project(name, private=False):
    return dict(nameWithOwner=OWNER+'/'+name, isPrivate=private,
                description='Test <script> and [link](url)', primaryLanguage={'name':'C++'},
                languages={'nodes':[{'name':'C++'}]}, repositoryTopics={'nodes':[]})


class PinTests(unittest.TestCase):
    def generate(self, *repos):
        with patch('selected.pinned_projects', return_value=repos):
            images, sections = selected()
            return images, sections['selected']

    def test_order_and_new_pin(self):
        images, md = self.generate(project('pqc-scanner'), project('new-tool'), project('argus'))
        self.assertLess(md.index('pqc.svg'), md.index('pin-2.svg'))
        self.assertLess(md.index('pin-2.svg'), md.index('argus.svg'))
        self.assertIn('01 / SECURITY', images['pqc'])
        self.assertIn('03 / ARTIFICIAL', images['argus'])
        self.assertIn('animation:move', images['pin-2'])
        self.assertNotIn('<script>', md)
        self.assertNotIn('[link]', md)

    def test_unpin_and_exclusions(self):
        images, md = self.generate(project(OWNER), project('clone'), project('secret', True))
        self.assertFalse(images)
        self.assertNotIn('secret', md)
        self.assertIn('repositories', md)

    def test_six_pins(self):
        images, md = self.generate(*(project('tool-'+str(i)) for i in range(6)))
        self.assertEqual(len(images), 6)
        self.assertEqual(md.count('<img '), 6)


if __name__ == '__main__':
    unittest.main()
