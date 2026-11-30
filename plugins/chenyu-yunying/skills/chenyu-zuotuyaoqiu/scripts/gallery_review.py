"""Compare brief references with the submitted product links and downloaded gallery."""
import hashlib
import json
import runpy
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import BadZipFile

SKILLS = Path(__file__).resolve().parents[2]
GALLERY = {'main', 'gallery'}


def _json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _artifact(folder, name):
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ValueError(f'缺少图册证据文件 {Path(name).name}')
    return path


def _is_binary_xls(file):
    # WPS can embed a ZIP of pictures inside a binary XLS workbook.
    with file.open('rb') as stream:
        return stream.read(8) == bytes.fromhex('D0CF11E0A1B11AE1')


def _input_links(inputs, extractor):
    if not inputs:
        return []
    urls = []
    for file in inputs:
        if file.suffix.lower() == '.xls' and _is_binary_xls(file):
            try:
                import xlrd
            except ImportError as exc:
                raise ValueError('请用文档运行环境核对旧版 XLS 的竞品链接') from exc
            with xlrd.open_workbook(str(file), formatting_info=True, on_demand=True) as book:
                for sheet in book.sheets():
                    for row in sheet.get_rows():
                        for cell in row:
                            if cell.ctype == xlrd.XL_CELL_TEXT:
                                urls.extend(extractor['URL'].findall(cell.value))
                    urls.extend(h.url_or_path for h in sheet.hyperlink_list if h.url_or_path)
        elif file.suffix.lower() in {'.xlsx', '.xlsm', '.xls'}:
            urls.extend(v['url'] for v in extractor['extract'](file, None)['links'])
        elif file.suffix.lower() in {'.txt', '.md', '.csv', '.tsv'}:
            urls.extend(extractor['URL'].findall(file.read_text(encoding='utf-8', errors='replace')))
    return urls


def _inventory(folder, record, key, crawler, adopted):
    if crawler['product_url'](record['final_url'])[:2] != key:
        raise ValueError('竞品站点或 ASIN 与来源不一致')
    page = _artifact(folder, record['snapshot']).read_bytes()
    if hashlib.sha256(page).hexdigest() != record['snapshot_sha256']:
        raise ValueError('竞品页面快照校验失败')
    parsed = crawler['parse_listing'](page.decode('utf-8'), key[1])
    if parsed.get('status') == 'failed':
        raise ValueError('竞品页面无法读取或变体身份不匹配')
    candidates = parsed.get('_image_candidates', [])
    gallery = {i['url'] for i in candidates if GALLERY.intersection(i['roles'])}
    main = {i['url'] for i in candidates if 'main' in i['roles']}
    if not main or parsed.get('_images_truncated') or record.get('image_summary', {}).get('discovery_truncated'):
        raise ValueError('缺少当前变体主图或图册发现不完整')
    images = {i['url']: i for i in record['images']}
    verified = {}
    optional = {i['url'] for i in candidates} & adopted
    for url in gallery | optional:
        image = images.get(url, {})
        if image.get('status') not in ('downloaded', 'duplicate'):
            raise ValueError('竞品图册仍有未读取的图片：' + url)
        file = _artifact(folder, image.get('local_path') or image['duplicate_of'])
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        if digest != image['sha256']:
            raise ValueError('竞品图片校验失败：' + url)
        verified[url] = digest
    return verified, {verified[url] for url in gallery}, main


def gallery_errors(package_path, package, research=None, inputs=None, uploaded_scene=None):
    """Native runs supply original in/ files independently of the model's brief."""
    if not isinstance(package, dict):
        return []
    run = package_path.parent.parent if package_path.parent.name == 'internal' else None
    native_inputs = [p for p in [run/'prompt.txt', *sorted((run/'in').glob('*'))] if p.is_file()] if run else []
    inputs = list(dict.fromkeys([*native_inputs, *(inputs or [])]))
    refs = [r for r in [package.get('primary_reference'), *(package.get('additional_references') or [])]
            if isinstance(r, dict)] if isinstance(package.get('additional_references', []), list) else []
    try:
        crawler = runpy.run_path(str(SKILLS/'chenyu-jingpin/scripts/fetch_competitor_listings.py'))
        extractor = runpy.run_path(str(SKILLS/'chenyu-yunying/scripts/extract_development_brief.py'))
        submitted = []
        for url in _input_links(inputs, extractor):
            # Product links pasted into prose are often followed by Chinese punctuation.
            url = url.rstrip('.,;)）】。；，')
            try:
                key = crawler['product_url'](url)[:2]
            except ValueError:
                host = (urlsplit(url).hostname or '').lower().removeprefix('www.')
                if host in {'amzn.to', 'amzn.eu', 'a.co'} or (host.startswith('amazon.') and crawler['ASIN_PATH'].search(urlsplit(url).path)):
                    raise ValueError('需要补齐可核对图册的站点和商品长链接：' + url)
                continue
            if key not in submitted:
                submitted.append(key)
        if not refs and not submitted:
            return []
        keys = [crawler['product_url'](ref['url'])[:2] for ref in refs]
        if set(submitted) - set(keys) or len(set(keys)) != len(keys):
            raise ValueError('作图包遗漏或重复了原始资料中的竞品链接')
        if submitted and keys[0] != submitted[0]:
            raise ValueError('主参考应为原始资料中的首链接')
        evidence = research or package_path.parent/'competitors'/'competitors.json'
        if not evidence.is_file():
            raise ValueError('有竞品链接，需先保存当前变体完整图册及竞品研究抓取记录')
        records = {(r['marketplace'], r['asin']): r for r in _json(evidence)['competitors']}
        design_assets = {}
        primary_main = set()
        for pos, (ref, key) in enumerate(zip(refs, keys)):
            if (ref['asin'].upper() != key[1] or ref.get('marketplace', key[0]) != key[0]
                    or key not in records or ref.get('coverage_status') == 'failed'):
                raise ValueError('缺少对应竞品的原始图册证据：' + '-'.join(key))
            adopted = {im.get('source_url') for im in ref.get('images', []) if im.get('mapped_task_ids')}
            urls, required, main = _inventory(evidence.parent, records[key], key, crawler, adopted)
            reviewed = set()
            for entry in ref.get('images', []):
                url = entry.get('source_url')
                if url in urls:
                    if entry.get('status') == 'failed':
                        raise ValueError('已抓取的来源图仍标记为未查看')
                    reviewed.add(urls[url])
                    design_assets[entry['id']] = (entry.get('asset'), urls[url])
                    if pos == 0 and url in main:
                        primary_main.add(entry['id'])
            if not required.issubset(reviewed):
                raise ValueError('作图包未逐张核对当前变体完整图册：' + '-'.join(key))
        for task in package.get('image_tasks', []):
            visual = task.get('visual_anchor') or {}
            anchor = visual.get('source_image_id')
            if anchor in design_assets:
                asset, digest = design_assets[anchor]
                slots = task.get('reference_images', task.get('embedded_reference_paths', []))
                slot = visual.get('reference_slot')
                if type(slot) is not int or not 1 <= slot <= len(slots) or Path(slots[slot - 1]).name != asset:
                    raise ValueError('竞品构图参考与本行嵌图位置不一致')
                if run and hashlib.sha256(_artifact(package_path.parent/'table-media', asset).read_bytes()).hexdigest() != digest:
                    raise ValueError('本行的竞品构图参考与已核对的来源原图不一致')
            if task.get('type') == 'main_image' and anchor not in primary_main:
                raise ValueError('主图须使用首链接当前变体主图作构图参考')
            if task.get('type') in {'scene','four_grid','closeup_scene','key_scene'} and anchor not in design_assets:
                if uploaded_scene and uploaded_scene(task, package, task.get('source_brief') or ''):
                    continue
                if any(m.get('source_image_id') in design_assets for m in task.get('content_mappings', [])):
                    continue
                raise ValueError(f"{task.get('id')} 场景构图需选用已核对的竞品参考，同时保留公司产品素材")
    except (OSError, KeyError, TypeError, ValueError, AttributeError, BadZipFile, ElementTree.ParseError) as exc:
        return ['竞品图册未通过核对：' + str(exc)]
    return []
