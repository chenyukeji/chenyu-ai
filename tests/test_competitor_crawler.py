import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/chenyu-yunying/skills/chenyu-jingpin/scripts/fetch_competitor_listings.py'
spec = importlib.util.spec_from_file_location('crawler', SCRIPT)
crawler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crawler)

PAGE = '''<html><head><title>Product</title></head><body>
<input id="ASIN" value="B012345678"><span id="productTitle">Étoile &amp; fête</span>
<div id="feature-bullets"><ul><li><span>Papier <b>doré</b></span></li>
<li>Décoration</li><li class="aok-hidden">Hidden</li></ul></div>
<div id="productDescription"><p>Pour la fête.</p><script>ignore()</script></div>
<div id="variation_color_name"><span class="selection">Or</span></div>
<div id="aplus"><p>Extra information</p></div>
<form><input id="productTitle" value=""></form></body></html>'''

IMAGE_PAGE = '''<html><body><input id="ASIN" value="B012345678">
<span id="productTitle">Title</span>
<div id="feature-bullets"><ul><li>Feature</li></ul></div>
<div id="productDescription">Description</div>
<img id="landingImage" data-old-hires="https://m.media-amazon.com/images/I/main.jpg">
<div id="aplus"><img data-src="https://m.media-amazon.com/images/I/aplus.png">
  <div style="background-image:url('https://m.media-amazon.com/images/I/background.jpg')"></div>
</div>
<div id="aplusBrandStory_feature_div">
  <img src="https://images-na.ssl-images-amazon.com/images/G/01/common/grey-pixel.gif">
  <a href="/dp/B087654321"><img data-src="https://m.media-amazon.com/images/I/other.jpg"></a>
</div>
</body></html>'''


class CrawlerTests(unittest.TestCase):
    def test_gallery_uses_current_variant_and_large_fallback(self):
        main = 'https://m.media-amazon.com/images/I/main.jpg'
        detail = 'https://m.media-amazon.com/images/I/detail.jpg'
        other = 'https://m.media-amazon.com/images/I/other.jpg'
        page = IMAGE_PAGE + """<script>var cfg = {'colorImages': {'initial': A.$.parseJSON('[{"hiRes":"%s"},{"hiRes":null,"large":"%s"}]'), "blue":[{"hiRes":"%s"}]}}</script>""" % (main, detail, other)
        result = crawler.parse_listing(page, 'B012345678')
        self.assertEqual([im['url'] for im in result['_image_candidates'] if 'gallery' in im['roles']], [main, detail])
        self.assertFalse(result['_images_truncated'])

    def test_incomplete_thumbnail_strip_blocks_only_missing_gallery_sources(self):
        def strip(*classes):
            return '<div id="altImages"><ul>' + ''.join(f'<li class="{cls}"></li>' for cls in classes) + '</ul></div>'
        incomplete = IMAGE_PAGE + strip('imageThumbnail', 'imageThumbnail', 'videoThumbnail')
        self.assertTrue(crawler.parse_listing(incomplete, 'B012345678')['_images_truncated'])
        complete = IMAGE_PAGE + strip('imageThumbnail', 'videoThumbnail')
        self.assertFalse(crawler.parse_listing(complete, 'B012345678')['_images_truncated'])

    def test_parse_quick_view_bullets(self):
        html = ('<span id="productTitle">Pearl necklace</span>'
                '<input id="ASIN" value="B012345678">'
                '<div id="feature-bullets"></div>'
                '<div id="pqv-feature-bullets"><ul>'
                '<li><span>Pearl necklace worn alone</span></li>'
                '<li><span>Gold-coloured chain</span></li>'
                '</ul></div>')
        result = crawler.parse_listing(html, 'B012345678')
        self.assertEqual(result['bullets'], [
            'Pearl necklace worn alone', 'Gold-coloured chain'
        ])
        self.assertEqual(result['field_status']['bullets'], 'read')

    def test_parse_fields_and_variants(self):
        result = crawler.parse_listing(PAGE, 'B012345678')
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['title'], 'Étoile & fête')
        self.assertEqual(result['bullets'], ['Papier doré', 'Décoration'])
        self.assertEqual(result['description'], 'Pour la fête.')
        self.assertEqual(result['description_source'], 'product_description')
        self.assertEqual(result['product_description'], 'Pour la fête.')
        self.assertEqual(result['selected_variant']['variation_color_name'], 'Or')
        self.assertEqual(result['aplus_text'], 'Extra information')

    def test_failures_and_partial(self):
        self.assertEqual(crawler.parse_listing('<title>Robot Check</title>', 'B012345678')['failure_reason'], 'access_challenge')
        self.assertEqual(crawler.parse_listing(PAGE, 'B087654321')['failure_reason'], 'page_asin_mismatch')
        partial = crawler.parse_listing('<span id="productTitle">Title</span>', 'B012345678')
        self.assertEqual(partial['status'], 'partial')
        self.assertEqual(partial['field_status']['description'], 'not_found_in_html')
        self.assertEqual(crawler.parse_listing('<title>Sign in</title>', 'B012345678')['status'], 'failed')

    def test_aplus_is_description_fallback(self):
        html = '''<input id="ASIN" value="B012345678">
        <span id="productTitle">Title</span>
        <div id="feature-bullets"><ul><li>Feature</li></ul></div>
        <div id="aplus_feature_div"><p>A+ description</p></div>'''
        result = crawler.parse_listing(html, 'B012345678')
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['description'], 'A+ description')
        self.assertEqual(result['description_source'], 'aplus')
        self.assertEqual(result['product_description'], '')
        self.assertEqual(result['aplus_text'], 'A+ description')
        self.assertTrue(any('A+ fallback' in warning for warning in result['warnings']))

    def test_urls(self):
        self.assertEqual(crawler.product_url('https://www.amazon.de/name/dp/B012345678/ref=x?th=1'),
                         ('DE', 'B012345678', 'https://www.amazon.de/dp/B012345678'))
        for url in ['https://amazon.de.evil.test/dp/B012345678', 'file:///etc/passwd',
                    'https://localhost/dp/B012345678', 'https://amazon.de/s?k=tree',
                    'https://user@amazon.de/dp/B012345678', 'https://amazon.de:8888/dp/B012345678']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                crawler.product_url(url)
        with self.assertRaises(ValueError):
            crawler.ProductRedirects().redirect_request(Request('https://amazon.de/dp/B012345678'),
                                                       None, 302, '', {}, 'https://amazon.fr/dp/B012345678')
        self.assertEqual(crawler.image_url('https://m.media-amazon.com/images/I/a.jpg'),
                         'https://m.media-amazon.com/images/I/a.jpg')
        for url in ['http://m.media-amazon.com/a.jpg',
                    'https://m.media-amazon.com.evil.test/a.jpg',
                    'https://user@m.media-amazon.com/a.jpg']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                crawler.image_url(url)

    def test_downloads_gallery_and_aplus_images(self):
        links = [{'url': 'https://amazon.de/dp/B012345678'}]
        def fetch(url, market, timeout):
            return IMAGE_PAGE, url, 200
        image_data = b'\x89PNG\r\n\x1a\n' + b'\x00' * 8 + (1200).to_bytes(4, 'big') + (800).to_bytes(4, 'big')
        def fetch_image(url, timeout):
            # Identical bytes verify file-hash dedup while retaining both roles.
            return image_data, url, 200, 'image/png'
        with tempfile.TemporaryDirectory() as tmp:
            result = crawler.collect({'links': links}, tmp, delay=0, fetch=fetch,
                                     fetch_image=fetch_image)
            competitor = result['competitors'][0]
            self.assertEqual(competitor['image_summary'], {
                'status': 'complete', 'discovered': 3, 'downloaded': 1,
                'duplicates': 2, 'failed': 0, 'discovery_truncated': False})
            self.assertEqual(competitor['images'][0]['roles'], ['main'])
            self.assertEqual(competitor['images'][0]['width'], 1200)
            self.assertEqual(competitor['images'][0]['height'], 800)
            self.assertEqual(competitor['images'][1]['roles'], ['aplus'])
            self.assertEqual(competitor['images'][1]['status'], 'duplicate')
            self.assertEqual(competitor['images'][2]['sources'], ['inline-background-image'])
            self.assertFalse(any('brand_story' in item['roles'] for item in competitor['images']))
            self.assertFalse(any(item['url'].endswith('/other.jpg') for item in competitor['images']))
            self.assertTrue((Path(tmp) / competitor['images'][0]['local_path']).exists())

    def test_image_failure_is_partial_not_silent(self):
        def fetch(url, market, timeout):
            return IMAGE_PAGE, url, 200
        def fetch_image(url, timeout):
            if url.endswith('aplus.png'):
                raise HTTPError(url, 503, 'Unavailable', {}, None)
            return b'GIF89a' + b'\x01\x00\x01\x00', url, 200, 'image/gif'
        with tempfile.TemporaryDirectory() as tmp:
            result = crawler.collect({'links': [{'url': 'https://amazon.de/dp/B012345678'}]},
                                     tmp, delay=0, fetch=fetch, fetch_image=fetch_image)
            summary = result['competitors'][0]['image_summary']
            self.assertEqual(summary['status'], 'partial')
            self.assertEqual(summary['failed'], 1)
            failed = [i for i in result['competitors'][0]['images'] if i['status'] == 'failed']
            self.assertEqual(failed[0]['failure_reason'], 'http_503')

    def test_dedup_snapshots_and_analyzer_contract(self):
        links = [{'url': 'https://amazon.fr/dp/B012345678?th=1', 'cell': 'A1'},
                 {'url': 'https://www.amazon.fr/dp/B012345678', 'cell': 'A2'},
                 {'url': 'https://amazon.de/dp/B012345678', 'cell': 'A3'},
                 {'url': 'https://example.com/supplier'}]
        calls = []
        def fetch(url, market, timeout):
            calls.append(url)
            return PAGE, url, 200
        with tempfile.TemporaryDirectory() as tmp:
            result = crawler.collect({'links': links}, tmp, delay=0, fetch=fetch)
            self.assertEqual(len(calls), 2)
            self.assertEqual(len(result['competitors'][0]['sources']), 2)
            self.assertEqual(len(result['skipped_links']), 1)
            self.assertEqual(result['summary']['complete'], 2)
            self.assertTrue((Path(tmp) / result['competitors'][0]['snapshot']).exists())
            self.assertEqual(json.loads((Path(tmp) / 'competitors.json').read_text(encoding='utf-8')), result)
            with self.assertRaises(ValueError):
                crawler.collect({'links': links}, tmp, fetch=fetch)

    def test_http_failure_continues_and_limit(self):
        def fetch(url, market, timeout):
            raise HTTPError(url, 503, 'Unavailable', {}, None)
        links = [{'url': 'https://amazon.de/dp/B012345678'}, {'url': 'https://amazon.fr/dp/B012345678'}]
        with tempfile.TemporaryDirectory() as tmp:
            result = crawler.collect({'links': links}, tmp, limit=1, delay=0, fetch=fetch)
            self.assertEqual(result['competitors'][0]['failure_reason'], 'http_503')
            self.assertEqual(result['summary']['failed'], 1)
            self.assertEqual(result['skipped_links'][0]['reason'], 'limit_reached')


if __name__ == '__main__':
    unittest.main()
