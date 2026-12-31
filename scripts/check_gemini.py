"""Exercise an uncached artwork request without modifying profile assets."""
import json
import os
import tempfile
import urllib.error
from pathlib import Path
from xml.etree import ElementTree

import motion


def check():
    if not os.getenv('GEMINI_FREE_API_KEY'):
        raise SystemExit('Missing GEMINI_FREE_API_KEY')
    sample = {
        'nameWithOwner': 'gurinderpreetbrraich-cyber/argus',
        'description': 'AI reasoning auditor that flags contradictory claims',
        'primaryLanguage': {'name': 'JavaScript'},
        'languages': {'nodes': [{'name': 'JavaScript'}]},
        'repositoryTopics': {'nodes': [{'topic': {'name': 'reasoning'}}]},
    }
    with tempfile.TemporaryDirectory() as folder:
        motion.CACHE = Path(folder)
        original = motion.generate

        def request(*args):
            try:
                return original(*args)
            except urllib.error.HTTPError as e:
                raw = e.read(4096).lower()
                reason = next((tag for tag in ('api_key_invalid','api key not valid',
                    'schema','too many states','invalid json','not supported',
                    'quota','permission','model','argument') if tag.encode() in raw),'request')
                raise SystemExit(f'Gemini HTTP {e.code}: {reason}') from None
            except ValueError as e:
                reason = str(e) if str(e) in {
                    'Invalid scene','Invalid layer','Invalid style','Invalid number',
                    'Invalid coordinates','Invalid radius','Invalid rectangle',
                    'Invalid path','Static plan'} else type(e).__name__
                raise SystemExit('Gemini response failed: '+reason) from None
            except Exception as e:
                raise SystemExit('Gemini response failed: ' + type(e).__name__) from None

        motion.generate = request
        svg = motion.artwork(sample, 1)
        data = json.loads(next(motion.CACHE.glob('*.json')).read_text())
        if data['source'] != 'gemini':
            raise SystemExit('Unexpected local fallback')
        ElementTree.fromstring(svg)
        print(f"Live Gemini OK: {motion.MODEL}, {len(data['layers'])} validated layers, SVG parsed")

        def blocked(*args):
            raise SystemExit('Cache miss on reorder')

        motion.generate = blocked
        if motion.artwork(sample, 2) != svg.replace('01 / JAVASCRIPT', '02 / JAVASCRIPT'):
            raise SystemExit('Reordered artwork changed')
        print('Cache reuse OK')


if __name__ == '__main__':
    check()
