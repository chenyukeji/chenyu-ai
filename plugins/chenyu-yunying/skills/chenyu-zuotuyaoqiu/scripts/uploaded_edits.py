"""Check the current upload and workbook before treating a gallery as an edit."""
import hashlib
import json
import re
from pathlib import Path
from zipfile import BadZipFile


def _instructions(book, sheet):
    # In the image edit template column B alternates title and instruction.
    with book.open('rb') as stream:
        binary = stream.read(8) == bytes.fromhex('D0CF11E0A1B11AE1')
    if binary:
        import xlrd
        try:
            with xlrd.open_workbook(str(book), on_demand=True) as wb:
                if sheet in wb.sheet_names():
                    return wb.sheet_by_name(sheet).col_values(1)
        except xlrd.biffh.XLRDError:
            return []
        return []
    from openpyxl import load_workbook
    with book.open('rb') as stream:
        wb = load_workbook(stream, read_only=True)
        try:
            return [v for v, in wb[sheet].iter_rows(min_col=2, max_col=2, values_only=True)]
        finally:
            wb.close()


def uploaded_edits(path, package):
    """Only the latest explicit request may replace online layout references."""
    if (not isinstance(package, dict) or path.parent.name != 'internal' or package.get('schema_version') != 4
            or package.get('primary_reference') or package.get('additional_references')):
        return False
    quote = package.get('scope_instruction')
    if not isinstance(quote, str):
        return False
    match = re.fullmatch(r'(?:请)?(只|仅)?用(?:本次)?(?:提供|上传)的([2-9二两三四五六七八九])张(?:图片|图)改图(即可)?[。！]?', quote)
    if not match or not (match[1] or match[3]):
        return False
    run = path.parent.parent
    count = int(match[2].translate(str.maketrans('二两三四五六七八九', '223456789')))
    try:
        prompt = (run/'prompt.txt').read_text(encoding='utf-8')
        prefix, current = prompt.split('\n本次调整要求：\n')
        if current.split('\n\n先读取原始需求及历史修改要求，')[0].strip() != quote:
            return False
        uploads = json.loads(prefix.split('\n历史资料与本次新增附件：\n')[-1])['references']
        names = {item['input'] for item in uploads}
        if len(names) != count or len(uploads) != count:
            return False
        for name in names:
            if not re.fullmatch(r'references_\d+_\d+\.(?:jpe?g|png|webp)', name, re.I):
                return False
            original, media = run/'in'/name, path.parent/'table-media'/name
            if (not original.is_file() or not media.is_file() or original.is_symlink() or media.is_symlink()
                    or not original.stat().st_size or original.stat().st_size != media.stat().st_size
                    or hashlib.sha256(original.read_bytes()).digest() != hashlib.sha256(media.read_bytes()).digest()):
                return False
        tasks = package['image_tasks']
        if len(tasks) < 2 or tasks[0]['type'] != 'main_image':
            return False
        if not package['products'] or not all(p['image_count'] == len(tasks) and p['image_count_instruction'] == quote
                   for p in package['products']):
            return False
        book, sheet = tasks[0]['source_ref'].removeprefix('in/').split('#')
        sheet, cell = sheet.split('!')
        if (Path(book).name != book or Path(book).suffix.lower() not in ('.xls', '.xlsx')
                or not re.fullmatch('p图要求', sheet, re.I) or cell != 'B2' or (run/'in'/book).is_symlink()):
            return False
        rows = _instructions(run/'in'/book, sheet)
        if len(rows) != 2 * len(tasks):
            return False
        own = {item['id']: item for item in package['own_images']}
        used = set()
        for index, task in enumerate(tasks, 1):
            refs = task['reference_images']
            anchor = task['visual_anchor']
            slot = anchor['reference_slot']
            source = own[anchor['source_image_id']]
            if (not refs or not set(refs) <= names or not 1 <= slot <= len(refs)
                    or source['asset'] != refs[slot-1] or source['source'] != 'in/'+source['asset']
                    or task['id'] not in source['mapped_task_ids']
                    or task['source_ref'] != f'in/{book}#{sheet}!B{2*index}'
                    or not task['source_brief'].strip() or task['source_brief'].strip() != rows[2*index-1].strip()):
                return False
            used.update(refs)
        return used == names
    except (OSError, BadZipFile, ImportError, KeyError, IndexError, ValueError, TypeError, AttributeError):
        return False
