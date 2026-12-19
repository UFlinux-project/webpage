import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from releases import DOWNLOAD, REPO, load_snapshot, normalize


class Downloads(unittest.TestCase):
    def release(self, name):
        record = dict(name=name, size=3024, sha256='b' * 64, url='https://invalid.example/')
        return dict(tag_name='v1.0.0', published_at='date', html_url=REPO, assets=[],
                    body='<!-- uflinux-images-v1 ' + json.dumps([record]) + ' -->')

    def test_external_round_trip_and_github_priority(self):
        for name in ('uflinux-1.0.0-pc-xfs-x86_64.img.zst', 'uflinux-1.0.0-aarch64.iso'):
            raw = self.release(name)
            url = REPO + '/releases/download/v1.0.0/' + name
            raw['assets'].append(dict(name=name+'.part00', browser_download_url=url+'.part00', size=12))
            current = normalize(raw)
            item, = current['assets']
            self.assertEqual(item['url'], DOWNLOAD + '/v1.0.0/' + name)
            with tempfile.TemporaryDirectory() as work:
                path = Path(work) / 'snapshot.json'
                path.write_text(json.dumps(current))
                self.assertEqual(load_snapshot(path), current)
                item['url'] += '/evil'
                path.write_text(json.dumps(current))
                with self.assertRaises(ValueError):
                    load_snapshot(path)
            raw['assets'].append(dict(name=name, browser_download_url=url, size=3024))
            self.assertEqual(normalize(raw)['assets'][0]['url'], url)

    def test_external_path_must_match_release(self):
        for name in ('../bad.iso', 'uflinux-1.0.1-aarch64.iso', 'uflinux-1.0.0-x86_64.iso.part00'):
            with self.assertRaises(ValueError):
                normalize(self.release(name))

    def test_only_x86_iso_prefers_verified_r2_metadata(self):
        name = 'uflinux-1.0.0-x86_64.iso'
        raw = self.release(name)
        raw['body'] = raw['body'].replace('"name":', '"provider":"r2","name":')
        raw['assets'].append(dict(name=name, size=3024, digest='sha256:'+'b'*64,
                                  browser_download_url=REPO + '/releases/download/v1.0.0/' + name))
        result = normalize(raw)
        item, = result['assets']
        self.assertEqual(item['url'], 'https://download2.uflinux.org/v1.0.0/' + name)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'snapshot.json'
            path.write_text(json.dumps(result))
            self.assertEqual(load_snapshot(path), result)
        raw['assets'][0]['size'] = 1
        with self.assertRaises(ValueError):
            normalize(raw)
        raw['body'] = raw['body'].replace('x86_64', 'aarch64')
        with self.assertRaises(ValueError):
            normalize(raw)
