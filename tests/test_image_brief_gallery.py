import hashlib
import json
import runpy
from pathlib import Path
from zipfile import ZipFile

SCRIPTS = Path(__file__).resolve().parents[1] / 'plugins/chenyu-yunying/skills'
audit = runpy.run_path(str(SCRIPTS/'chenyu-zuotuyaoqiu/scripts/gallery_review.py'))['gallery_errors']
ASIN = 'B012345678'
LINK = 'https://www.amazon.de/dp/' + ASIN


def example(tmp_path, count=2):
    run = tmp_path / 'run'
    internal = run/'internal'
    raw = internal/'competitors'
    media = internal/'table-media'
    for folder in (raw, media, run/'in'):
        folder.mkdir(parents=True)
    (run/'prompt.txt').write_text('用公司素材P图 ' + LINK)
    items, sources, markup = [], [], []
    for n in range(count):
        name = f'photo{n}.jpg'
        url = 'https://m.media-amazon.com/images/I/' + name
        payload = f'fixture image {n}'.encode()
        (raw/name).write_bytes(payload)
        (media/name).write_bytes(payload)
        items.append(dict(url=url, local_path=name, status='downloaded', sha256=hashlib.sha256(payload).hexdigest()))
        sources.append(dict(id=name, asset=name, source_url=url, mapped_task_ids=['main', 'scene']))
        markup.append(f'<img data-old-hires="{url}">')
    page = f'<input id="ASIN" value="{ASIN}"><span id="productTitle">Example</span>' + ''.join(markup)
    (raw/'page.html').write_text(page)
    record = dict(asin=ASIN, marketplace='DE', final_url=LINK, snapshot='page.html',
                  snapshot_sha256=hashlib.sha256(page.encode()).hexdigest(), images=items)
    (raw/'competitors.json').write_text(json.dumps({'competitors':[record]}))
    tasks = [dict(id=kind, type=typ, visual_anchor=dict(source_image_id=im['id'], reference_slot=1),
                  reference_images=['table-media/' + im['asset']])
             for kind, typ, im in [('main','main_image',sources[0]), ('scene','key_scene',sources[-1])]]
    package = dict(primary_reference=dict(asin=ASIN, marketplace='DE', url=LINK,
                   coverage_status='complete', images=sources), image_tasks=tasks)
    return internal/'image-brief-package.json', package


def test_complete_current_gallery_and_actual_single_image_gallery(tmp_path):
    for count in (1, 3):
        path, package = example(tmp_path/str(count), count)
        assert not audit(path, package)


def test_one_screenshot_and_a_coverage_note_do_not_replace_the_gallery(tmp_path):
    path, package = example(tmp_path)
    ref = package['primary_reference']
    ref.update(images=ref['images'][:1], coverage_note='用公司素材P图，已看开发表主图')
    for state in ('partial','complete'):
        ref['coverage_status'] = state
        assert audit(path, package)
    (path.parent/'competitors/competitors.json').unlink()
    assert audit(path, package)


def test_link_in_uploaded_workbook_cannot_be_omitted(tmp_path):
    path, package = example(tmp_path)
    run = path.parent.parent
    (run/'prompt.txt').write_text('用公司素材P图')
    own_only = {'image_tasks': []}
    assert not audit(path, own_only)
    # Match a workbook containing the product URL only in an external cell hyperlink.
    s = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    with ZipFile(run/'in/development.xlsx', 'w') as z:
        z.writestr('xl/workbook.xml', f'<workbook xmlns="{s}" xmlns:r="{rel}"><sheets><sheet name="开发" r:id="r1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml', f'<worksheet xmlns="{s}" xmlns:r="{rel}"><hyperlinks><hyperlink ref="A1" r:id="r2"/></hyperlinks></worksheet>')
        z.writestr('xl/worksheets/_rels/sheet1.xml.rels', f'<Relationships><Relationship Id="r2" TargetMode="External" Target="{LINK}"/></Relationships>')
    assert audit(path, own_only, inputs=[])
    assert not audit(path, package)


def test_downloads_current_identity_and_web_row_must_match(tmp_path):
    path, package = example(tmp_path)
    report = path.parent/'competitors/competitors.json'
    data = json.loads(report.read_text())
    data['competitors'][0]['images'][1]['status'] = 'failed'
    report.write_text(json.dumps(data))
    assert audit(path, package)
    data['competitors'][0]['images'][1]['status'] = 'downloaded'
    report.write_text(json.dumps(data))
    package['image_tasks'][1]['visual_anchor']['source_image_id'] = 'company-photo'
    assert audit(path, package)
    package['image_tasks'][1]['visual_anchor']['source_image_id'] = 'photo1.jpg'
    (path.parent/'table-media/photo1.jpg').write_bytes(b'wrong embedded file')
    assert audit(path, package)
    data['competitors'][0]['final_url'] = LINK.replace(ASIN, 'B087654321')
    report.write_text(json.dumps(data))
    assert audit(path, package)


def test_binary_xls_with_embedded_zip_uses_the_binary_reader(tmp_path):
    detect = runpy.run_path(str(SCRIPTS/'chenyu-zuotuyaoqiu/scripts/gallery_review.py'))['_is_binary_xls']
    book = tmp_path/'brief.xls'
    book.write_bytes(bytes.fromhex('D0CF11E0A1B11AE1'))
    with ZipFile(book, 'a') as archive:
        archive.writestr('embedded/picture.bin', b'picture')
    assert detect(book)
    with ZipFile(book, 'w') as archive:
        archive.writestr('xl/workbook.xml', '<workbook/>')
    assert not detect(book)
