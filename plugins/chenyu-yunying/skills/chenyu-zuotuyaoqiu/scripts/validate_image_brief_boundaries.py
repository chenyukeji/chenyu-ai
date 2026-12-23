"""Validate image brief content and visual evidence independently."""
import argparse
import json
import re
import unicodedata
from pathlib import Path


IMAGE_TEXT_KEYS = {'on_image_text', 'image_text', 'overlay_text', '上图文字', '图片文案'}
COPY_FIELD_STRUCTURE = re.compile(
    r'(?i)\b(?:search terms|seo keywords?|keyword coverage|bullet point [1-5]|bullet [1-5])\b'
    r'|(?:搜索词|关键词覆盖|五点[一二三四五1-5]|卖点[一二三四五1-5])'
)
REFERENCE_NUMBER = re.compile(r'参考图(?:片)?\s*(\d+)')
MAIN_STYLES = {'clean_white', 'white_with_use_inset', 'scene_hero'}
IDENTITY_LOCK_FIELDS = (
    'shape_structure', 'color_pattern', 'quantity_components',
    'accessories_packaging',
)
MEASUREMENT = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?)(?:\s*[–—−-]\s*(\d+(?:\.\d+)?))?\s*(cm|in)\b', re.I)


def dimension_label_error(label):
    values = {'cm': [], 'in': []}
    for first, second, unit in MEASUREMENT.findall(label):
        values[unit.lower()].append([float(first)] + ([float(second)] if second else []))
    if len(values['cm']) != 1 or len(values['in']) != 1:
        return 'must pair one cm value/range with one in value/range'
    if len(values['cm'][0]) != len(values['in'][0]):
        return 'cm and in ranges must have the same number of endpoints'
    if any(abs(cm / 2.54 - inch) > 0.06
           for cm, inch in zip(values['cm'][0], values['in'][0])):
        return 'cm and in values do not convert using 2.54'
    return ''


def words(value):
    return re.findall(
        r'[^\W_]+', unicodedata.normalize('NFC', str(value)).casefold(), re.UNICODE
    )


def walk_strings(value, path='$'):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk_strings(item, f'{path}.{key}')
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_strings(item, f'{path}[{index}]')
    elif isinstance(value, str) and value.strip():
        yield path, value.strip()


def _non_empty_strings(value):
    return (
        isinstance(value, list) and bool(value)
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def _mapping_sources(tasks, task_ids, field, image_id):
    values = set()
    for task_id in task_ids:
        task = tasks.get(task_id, {})
        items = list(task.get(field, []))
        if field == 'text_mappings':
            items.extend(task.get('scene_cells', []))
        for item in items:
            if isinstance(item, dict) and item.get('source_image_id') == image_id:
                source_key = 'source_content' if field == 'content_mappings' else 'source_text'
                output_key = 'output_content' if field == 'content_mappings' else 'output_text'
                if str(item.get(source_key, '')).strip() and str(item.get(output_key, '')).strip():
                    values.add(str(item[source_key]).strip())
    return values


def validate_omitted_images(seen_images, errors):
    """Require inspectable omissions; do not infer visual similarity from counts."""
    reasons = {}
    for image_id, (_, source) in seen_images.items():
        reason = str(source.get('omitted_reason', '')).strip()
        if not reason:
            continue
        path = f'$.reference_images[{image_id}]'
        if source.get('status') == 'failed':
            continue  # A failed read has no visual content to describe.
        content = source.get('content_elements', [])
        if not _non_empty_strings(content):
            errors.append(f'{path} omitted readable image requires actual content_elements')
        normalized = ' '.join(words(reason))
        if normalized in {'重复', '其他变体', '其他字母', '无新增价值', '不适用',
                          'duplicate', 'irrelevant', 'no added value'}:
            errors.append(f'{path}.omitted_reason must explain the specific visual decision')
        duplicates = source.get('duplicate_of', [])
        if duplicates or re.search(r'重复|近似图|\bduplicat(?:e|es|ed)\b', reason, re.I):
            if not _non_empty_strings(duplicates):
                errors.append(f'{path}.duplicate_of must cite retained source image IDs')
                continue
            for retained_id in duplicates:
                _, retained = seen_images.get(retained_id, ({}, {}))
                if (retained_id == image_id or not retained.get('mapped_task_ids')
                        or retained.get('omitted_reason') or retained.get('status') == 'failed'):
                    errors.append(f'{path}.duplicate_of must cite an adopted source: {retained_id}')
        else:
            reasons.setdefault(normalized, []).append(image_id)
    for image_ids in reasons.values():
        if len(image_ids) > 1:
            errors.append('$.reference_images reuse a blanket omitted_reason; explain each '
                          'image or cite duplicate_of: ' + ', '.join(image_ids))


def explicit_final_scene(task, image_brief=None):
    """Validate the requested exception to the default final scene layout."""
    source = task.get('final_scene_instruction')
    if task.get('type') != 'scene' or not isinstance(source, dict):
        return False
    quote, layout = source.get('quote'), source.get('layout')
    if not isinstance(quote, str) or not 1 <= len(quote.strip()) <= 1200:
        return False
    if layout == 'two_panel':
        return bool(re.search(r'两格|双格|两联|双联|双幅拼图|(?:两|二|2)[张幅]图?(?:片|像)?[^，。；\n]{0,12}(?:拼|合成|组合成)|two[- ]panel|diptych', quote, re.I))
    if layout == 'three_panel':
        return bool(re.search(r'三格|三联|three.panel', quote, re.I))
    if layout == 'six_panel':
        cells = task.get('scene_cells')
        if not isinstance(cells, list) or len(cells) != 6 or not all(isinstance(c, dict) for c in cells):
            return False
        for field in ('position', 'output_scene'):
            values = [cell.get(field) for cell in cells]
            if not all(isinstance(v, str) and v.strip() for v in values) or len({v.strip() for v in values}) != 6:
                return False
        brief = task.get('source_brief')
        if brief is not None and (not isinstance(brief, str) or quote.strip() != brief.strip()):
            return False
        if re.search(r'六(?:宫)?格|6(?:宫)?格|six[- ]panel', quote, re.I):
            return True
        return ('多场景图' in quote and re.findall(r'第([一二三四五六七八九十]+)个场景', quote)
                == list('一二三四五六'))
    if layout == 'single_scene':
        return bool(re.search(r'单幅|单景|一张[^。\n]{0,60}场景|single.scene', quote, re.I)
                    or uploaded_final_scene(task, image_brief, quote))
    return False


def uploaded_final_scene(task, image_brief, quote):
    """Accept a single scene from the example explicitly cited in its workbook row."""
    brief = task.get('source_brief')
    if (not image_brief or image_brief.get('schema_version') not in (2, 3, 4)
            or task.get('scene_mode') != 'single_scene'
            or not isinstance(brief, str) or quote.strip() != brief.strip()
            or not re.match(r'\s*(?:请\s*)?(?:参考|参照|按|沿用)\s*(?:(?:本行|原表)(?:的)?)?\s*例图', quote)
            or re.search(r'四宫格|四格|拼图|多格|\bcollage\b', quote, re.I)):
        return False
    anchor, sources = task.get('visual_anchor'), image_brief.get('own_images')
    images = task.get('reference_images', task.get('embedded_reference_paths', []))
    if not isinstance(anchor, dict) or not isinstance(sources, list) or not isinstance(images, list):
        return False
    source_id, slot = anchor.get('source_image_id'), anchor.get('reference_slot')
    if not isinstance(source_id, str) or not source_id or type(slot) is not int or not 1 <= slot <= len(images):
        return False
    matches = [s for s in sources if isinstance(s, dict) and s.get('id') == source_id]
    if len(matches) != 1:
        return False
    source = matches[0]
    location, asset, mapped = source.get('source'), source.get('asset'), source.get('mapped_task_ids')
    return (isinstance(location, str) and bool(re.fullmatch(r'in/[^/\\#]+\.(?:xlsx|xls)#[^#\r\n]+', location, re.I))
            and isinstance(mapped, list) and task.get('id') in mapped
            and isinstance(asset, str) and isinstance(images[slot - 1], str)
            and Path(images[slot - 1]).name == asset)


def single_uploaded_edit(image_brief, product, tasks):
    """Recognize a one-image edit anchored to an uploaded original."""
    if (image_brief.get('schema_version') not in (2, 3, 4) or len(image_brief['products']) != 1
            or len(tasks) != 1 or product.get('image_count') != 1):
        return ''
    task = tasks[0]
    quote = product.get('image_count_instruction')
    if (not isinstance(quote, str)
            or not re.search(r'修改|改成|改为|调为|缩放|裁剪|换.{0,6}背景|去掉|移除|删掉|替换|保留|不变|\b(?:edit|resize|crop|remove|replace|retain|keep)\b', quote, re.I)
            or task.get('output_count', 1) != 1):
        return ''
    anchor = task.get('visual_anchor')
    sources = image_brief.get('own_images')
    embedded = task.get('reference_images', task.get('embedded_reference_paths', []))
    if (not isinstance(anchor, dict) or not isinstance(sources, list)
            or not isinstance(embedded, list) or len(embedded) != 1
            or anchor.get('reference_slot') != 1):
        return ''
    for source in sources:
        if not isinstance(source, dict) or source.get('id') != anchor.get('source_image_id'):
            continue
        path = source.get('source')
        if isinstance(path, str) and Path(path).parts[:1] == ('in',) and len(Path(path).parts) == 2:
            return quote.strip()
    return ''


def exact_replacement_dimension(label, quote):
    """Preserve the exact requested slash label when its units are inferable."""
    number = r'\d+(?:\.\d+)?'
    pair = rf'{number}/{number}cm'
    match = re.search(
        rf'(?<![\d.])({pair})[”"’\s]*(?:改成|改为|替换为|替换成|to)\s*[“"‘]?({pair})(?![A-Za-z0-9.])',
        quote, re.I,
    )
    return bool(match and label == match[2]
                and not dimension_label_error(label.replace('/', 'in/', 1)))



def validate_gallery_focus(task, products, own_images, edit_quote, errors):
    path = f"$.image_tasks[{task['id']}]"
    instructions = str(task.get('instructions') or '')
    routed = task.get('product_ids')
    product_ids = set(routed) if _non_empty_strings(routed) else set()
    # Reference paths stay in the evidence package. Literal requested overlay text may include a filename.
    execution_text = instructions
    for line in str(task.get('on_image_text') or '').splitlines():
        if line.strip():
            execution_text = execution_text.replace(line.strip(), '')
    if re.search(r'[\w-]+\.(?:png|jpe?g|webp|heic|xlsx?|xlsm)(?![a-z0-9])', execution_text, re.I):
        errors.append(f'{path}.instructions must use embedded reference numbers instead of filenames')
    answer = task.get('new_information')
    if not isinstance(answer, str) or not answer.strip() or answer.strip() not in instructions:
        errors.append(f'{path}.new_information must describe a visible answer in the final instructions')

    checks = task.get('product_checks')
    covered = set()
    for item in checks if isinstance(checks, list) else []:
        if not isinstance(item, dict):
            errors.append(f'{path}.product_checks entries must be objects')
            continue
        pid = item.get('product_id')
        if not isinstance(pid, str):
            errors.append(f'{path}.product_checks needs a valid product_id')
            continue
        product = products.get(pid, {})
        refs = {product.get('product_content_image_id'), product.get('product_content_image_source_ref')}
        for own in own_images:
            if (isinstance(own, dict) and task['id'] in (own.get('mapped_task_ids') or [])
                    and (own.get('product_id') == pid or (not own.get('product_id') and product_ids == {pid}))):
                refs.add(own.get('id'))
        expected, source = item.get('expected'), item.get('source_ref')
        if (not product or pid not in product_ids or not isinstance(source, str) or not source.strip()
                or source not in refs or not isinstance(expected, str) or not expected.strip()
                or expected.strip() not in instructions):
            errors.append(f'{path}.product_checks requires current variant evidence and a visible detail in instructions')
        else:
            covered.add(pid)
    if not product_ids or covered != product_ids:
        errors.append(f'{path}.product_checks must cover each product in this image')

    if task.get('type') != 'size' or edit_quote:
        return
    labels = task.get('dimension_labels')
    arrows = task.get('dimension_arrows')
    bound = []
    clauses = re.split(r'[。；;\n]', instructions)
    for arrow in arrows if isinstance(arrows, list) else []:
        if not isinstance(arrow, dict):
            continue
        parts = [arrow.get(key) for key in ('label', 'endpoints', 'placement')]
        if all(isinstance(v, str) and v.strip() for v in parts) and any(
                all(v in clause for v in parts) for clause in clauses):
            bound.append(parts[0])
    if (not isinstance(labels, list) or not all(isinstance(v, str) for v in labels)
            or not isinstance(arrows, list) or len(bound) != len(arrows) or sorted(bound) != sorted(labels)):
        errors.append(f'{path}.dimension_arrows must bind each label to its endpoints and placement in the same instruction')


def validate_gallery_plan(product, product_tasks, errors):
    """Check one variant's size decision and visible uses, without fixing middle slots."""
    path = f'$.products[{product["id"]}].gallery_plan'
    plan = product.get('gallery_plan')
    if not isinstance(plan, dict):
        errors.append(f'{path} is required for a new gallery (see references/excel-delivery.md)')
        return
    for key in ('category', 'reference_priorities', 'size_reason'):
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            errors.append(f'{path}.{key} must explain the plan for this product')

    size = plan.get('size')
    has_size = any(task.get('type') == 'size' for task in product_tasks)
    if size not in ('show', 'pending', 'omit'):
        errors.append(f'{path}.size must be show, pending or omit')
    elif has_size != (size != 'omit'):
        errors.append(f'{path}.size={size} conflicts with the size tasks for this variant')
    if size == 'pending':
        errors.append(f'{path}.size still needs verified measurements: {plan.get("size_reason", "")}')

    wearable = plan.get('wearable')
    views = plan.get('use_views')
    if not isinstance(wearable, bool) or not isinstance(views, dict):
        errors.append(f'{path} needs a wearable boolean and a use_views object keyed by task ID')
        return
    instructions = {str(t['id']).strip(): str(t.get('instructions', '')) for t in product_tasks}
    seen = set()
    for task_id, phrase in views.items():
        key = ''.join(words(phrase)) if isinstance(phrase, str) else ''
        if not key or phrase not in instructions.get(task_id, ''):
            errors.append(f'{path}.use_views[{task_id}] must quote actual use from the instructions for this variant')
        elif key in seen:
            errors.append(f'{path}.use_views[{task_id}] repeats the same view')
        else:
            seen.add(key)
    target = 2 if wearable else 1
    reason = plan.get('use_exception')
    if len(seen) < target and not (isinstance(reason, str) and reason.strip()):
        errors.append(f'{path} needs {target} distinct use_views or a specific use_exception')


def validate_visual_contract(image_brief, errors, *, edit_sheet=False, require_plan=False):
    """Validate product identity, task planning and all reference inventories."""
    if not isinstance(image_brief, dict):
        errors.append('$ image brief must be an object')
        return

    products = image_brief.get('products')
    if not isinstance(products, list) or not products:
        errors.append('$.products must contain at least one product from 产品内容')
        return
    product_images = {}
    product_image_sources = {}
    for index, product in enumerate(products):
        if not isinstance(product, dict):
            errors.append(f'$.products[{index}] must be an object')
            continue
        product_id = str(product.get('id', '')).strip()
        image_id = str(product.get('product_content_image_id', '')).strip()
        if not product_id or not image_id:
            errors.append(
                f'$.products[{index}] requires id and product_content_image_id'
            )
            continue
        if product_id in product_images:
            errors.append(f'$.products contains duplicate id: {product_id}')
        product_images[product_id] = image_id
        image_source = str(product.get('product_content_image_source', '')).strip()
        if image_source not in ('own_main', 'supplier', 'confirmed_reference_main', 'first_reference_main'):
            errors.append(
                f'$.products[{index}].product_content_image_source must be '
                'own_main, supplier, or confirmed_reference_main (legacy first_reference_main accepted)'
            )
        source_ref = str(product.get('product_content_image_source_ref', '')).strip()
        if not source_ref:
            errors.append(f'$.products[{index}].product_content_image_source_ref is required')
        product_image_sources[product_id] = (image_source, source_ref)
        if not str(product.get('visual_direction', '')).strip():
            errors.append(f'$.products[{index}].visual_direction is required')
        if image_source in ('confirmed_reference_main', 'first_reference_main'):
            if not str(product.get('matching_basis', '')).strip():
                errors.append(f'$.products[{index}].matching_basis is required for reference identity')
        if 'own_main_image_id' not in product or 'supplier_image_id' not in product:
            errors.append(
                f'$.products[{index}] must record own_main_image_id and '
                'supplier_image_id candidate checks (empty when unavailable)'
            )
        own_main_id = str(product.get('own_main_image_id', '')).strip()
        supplier_id = str(product.get('supplier_image_id', '')).strip()
        expected_source = 'own_main' if own_main_id else (
            'supplier' if supplier_id else image_source
        )
        if image_source != expected_source or (not own_main_id and not supplier_id
                and image_source not in ('confirmed_reference_main', 'first_reference_main')):
            errors.append(
                f'$.products[{index}] must choose image source in '
                'own_main → supplier → confirmed_reference_main order'
            )
        if own_main_id and image_id != own_main_id:
            errors.append(f'$.products[{index}] must use its own_main_image_id')
        elif not own_main_id and supplier_id and image_id != supplier_id:
            errors.append(f'$.products[{index}] must use its supplier_image_id')

    task_list = image_brief.get('image_tasks')
    if not isinstance(task_list, list) or not task_list:
        errors.append('$.image_tasks must contain the actual dynamic image plan')
        return
    tasks = {}
    for index, task in enumerate(task_list):
        if not isinstance(task, dict):
            errors.append(f'$.image_tasks[{index}] must be an object')
            continue
        task_id = str(task.get('id', '')).strip()
        if not task_id:
            errors.append(f'$.image_tasks[{index}] requires id')
            continue
        if task_id in tasks:
            errors.append(f'$.image_tasks contains duplicate id: {task_id}')
        tasks[task_id] = task
        if not str(task.get('new_information', '')).strip():
            errors.append(f'$.image_tasks[{index}].new_information is required')
        instructions = str(task.get('instructions', ''))
        if not instructions.strip():
            errors.append(f'$.image_tasks[{index}].instructions is required')
        references = task.get('reference_images', task.get('embedded_reference_paths'))
        if references is not None:
            if not isinstance(references, list) or len(references) > 4 or any(not isinstance(p, str) or not p.strip() for p in references):
                errors.append(f'$.image_tasks[{index}].reference_images must list up to four embedded image paths')
            else:
                mentioned = {int(number) for number in REFERENCE_NUMBER.findall(instructions)}
                expected = set(range(1, len(references) + 1))
                for number in sorted(expected - mentioned):
                    errors.append(f'$.image_tasks[{index}].instructions missing usage for embedded reference {number}')
                for number in sorted(mentioned - expected):
                    errors.append(f'$.image_tasks[{index}].instructions cites non-embedded reference {number}')
        product_ids = task.get('product_ids')
        if not _non_empty_strings(product_ids):
            errors.append(f'$.image_tasks[{index}].product_ids must be non-empty')
            product_ids = []
        unknown_products = [item for item in product_ids if item not in product_images]
        if unknown_products:
            errors.append(
                f'$.image_tasks[{index}] references unknown products: '
                + ', '.join(unknown_products)
            )

    final_scene_tasks = set()
    single_edits = {}
    for product in products:
        if not isinstance(product, dict) or product.get('id') not in product_images:
            continue
        product_id = product['id']
        product_tasks = [
            task for task in tasks.values()
            if product_id in task.get('product_ids', [])
        ]
        expected_count = product.get('image_count', 7)
        if type(expected_count) is not int or expected_count < 1:
            errors.append(f'$.products[{product_id}].image_count must be a positive integer')
            expected_count = 7
        if expected_count != 7:
            instruction = product.get('image_count_instruction')
            if not isinstance(instruction, str) or not instruction.strip():
                errors.append(
                    f'$.products[{product_id}] non-default image_count requires '
                    'image_count_instruction citing the user request'
                )
        if len(product_tasks) != expected_count:
            errors.append(
                f'$.image_tasks must contain {expected_count} tasks for product {product_id}; '
                f'found {len(product_tasks)}'
            )
        edit_quote = single_uploaded_edit(image_brief, product, product_tasks)
        if edit_quote:
            single_edits[product_tasks[0]['id']] = edit_quote
        task_types = [task.get('type') for task in product_tasks]
        if expected_count > 1 and (not task_types or task_types[0] != 'main_image' or task_types.count('main_image') != 1):
            errors.append(f'$.image_tasks for product {product_id} must start with exactly one main_image')
        if expected_count > 1:
            if not edit_sheet and (require_plan or 'gallery_plan' in product):
                validate_gallery_plan(product, product_tasks, errors)
            final = product_tasks[-1] if product_tasks else {}
            if final:
                final_scene_tasks.add(final['id'])
            if not edit_sheet and final.get('type') != 'four_grid' and not explicit_final_scene(final, image_brief):
                errors.append(f'$.image_tasks for product {product_id} must end with a four_grid scene image')
        seen_information = set()
        seen_questions = set()
        seen_modules = {}
        for task in product_tasks:
            information = ' '.join(words(task.get('new_information', '')))
            if information and information in seen_information:
                errors.append(f'$.image_tasks for product {product_id} repeats new_information: {task["id"]}')
            seen_information.add(information)
            if image_brief.get('schema_version') == 4:
                raw = task.get('buyer_question')
                question = ''.join(words(raw)) if isinstance(raw, str) else ''
                if not question or question in seen_questions:
                    errors.append(f'$.image_tasks for product {product_id} requires a distinct buyer_question: {task["id"]}')
                seen_questions.add(question)
                # The same reference can support different facts. Compare the mapped
                # visual content, not merely the source image, title or background.
                modules = frozenset(
                    (m['source_image_id'], ''.join(words(m['source_content'])))
                    for m in (task.get('content_mappings') or []) if isinstance(m, dict)
                    and isinstance(m.get('source_image_id'), str) and isinstance(m.get('source_content'), str)
                    and m['source_image_id'] and m['source_content'].strip()
                )
                for peer in seen_modules.get(modules, []) if modules else []:
                    differences = task.get('distinct_from')
                    detail = differences.get(peer) if isinstance(differences, dict) else None
                    if not isinstance(detail, str) or not detail.strip() or detail not in task.get('instructions', ''):
                        errors.append(f'{task["id"]} reuses the same visual modules as {peer}; merge or give a visible distinct_from detail')
                seen_modules.setdefault(modules, []).append(task['id'])

    products_by_id = {p['id']: p for p in products if isinstance(p, dict) and isinstance(p.get('id'), str)}
    for task_id, task in tasks.items():
        if image_brief.get('schema_version') == 4:
            validate_gallery_focus(task, products_by_id, image_brief.get('own_images') or [],
                                   single_edits.get(task_id), errors)
        task_type = task.get('type')
        if 'final_scene_instruction' in task and (task_id not in final_scene_tasks or not explicit_final_scene(task, image_brief)):
            errors.append(f'$.image_tasks[{task_id}] final_scene_instruction requires an explicit final scene layout')
        if task_type not in {'main_image', 'detail', 'feature', 'advantage', 'process', 'packaging', 'size', 'scene', 'closeup_scene', 'key_scene', 'four_grid'}:
            errors.append(f'$.image_tasks[{task_id}] has unsupported type: {task_type}')
        if task_type in ('scene', 'closeup_scene', 'key_scene'):
            if not str(task.get('scene_mode', '')).strip():
                errors.append(
                    f'$.image_tasks[{task_id}] {task_type} requires scene_mode'
                )
        instructions = str(task.get('instructions', ''))
        on_image_text = str(task.get('on_image_text', ''))
        edit_quote = single_edits.get(task_id, '')
        if task_type == 'size':
            evidence = task.get('dimension_source', {})
            if (not isinstance(evidence, dict)
                    or evidence.get('kind') not in ('own_measurement', 'development', 'confirmed_same_product')
                    or evidence.get('status') == 'missing'
                    or not str(evidence.get('source_ref') or '').strip()):
                errors.append(f'$.image_tasks[{task_id}] requires a traceable dimension_source for this product')
            elif evidence['kind'] == 'confirmed_same_product' and not str(evidence.get('matching_basis') or '').strip():
                errors.append(f'$.image_tasks[{task_id}] dimension_source requires matching_basis')
            support = task.get('supporting_visual')
            if not isinstance(support, dict):
                errors.append(
                    f'$.image_tasks[{task_id}] size task requires supporting_visual'
                )
            else:
                kind = support.get('kind')
                if kind not in ('detail', 'scene', 'both', 'none'):
                    errors.append(
                        f'$.image_tasks[{task_id}].supporting_visual.kind must be '
                        'detail, scene, both, or none'
                    )
                elif kind == 'none':
                    if not (str(support.get('user_instruction') or '').strip()
                            or str(support.get('design_reason') or '').strip()):
                        errors.append(
                            f'$.image_tasks[{task_id}] pure size image requires '
                            'supporting_visual.user_instruction or design_reason'
                        )
                else:
                    description = str(support.get('description', '')).strip()
                    if not description or not str(support.get('source_ref', '')).strip():
                        errors.append(
                            f'$.image_tasks[{task_id}] supporting_visual requires '
                            'description and source_ref'
                        )
                    if not str(support.get('dimension_relevance', '')).strip():
                        errors.append(f'$.image_tasks[{task_id}] supporting_visual requires dimension_relevance')
                    if description and description not in instructions:
                        errors.append(
                            f'$.image_tasks[{task_id}] final instructions omit '
                            f'supporting visual: {description}'
                        )
                    for other_id, other in tasks.items():
                        if other_id == task_id or not isinstance(other, dict):
                            continue
                        own_products = task.get('product_ids', [])
                        other_products = other.get('product_ids', [])
                        if not isinstance(own_products, list) or not isinstance(other_products, list):
                            continue
                        if not set(item for item in own_products if isinstance(item, str)).intersection(
                                item for item in other_products if isinstance(item, str)):
                            continue
                        if description and description.casefold() in str(
                                other.get('instructions', '')).casefold():
                            errors.append(
                                f'$.image_tasks[{task_id}] supporting visual '
                                f'repeats task {other_id}: {description}'
                            )
            heading = task.get('size_heading', 'Product Size')
            override_reason = str(task.get('size_heading_override_reason', '')).strip()
            if heading != 'Product Size' and not override_reason:
                errors.append(
                    f'$.image_tasks[{task_id}] size heading override requires '
                    'size_heading_override_reason citing the user request'
                )
            if not isinstance(heading, str):
                errors.append(f'$.image_tasks[{task_id}].size_heading must be a string')
            elif heading and (heading not in instructions or heading not in on_image_text):
                errors.append(
                    f'$.image_tasks[{task_id}] size heading {heading!r} must appear '
                    'in final instructions and on_image_text'
                )
            if not _non_empty_strings(task.get('dimension_labels')):
                errors.append(f'$.image_tasks[{task_id}] size task requires dimension_labels')
            else:
                for label in task['dimension_labels']:
                    reason = dimension_label_error(label)
                    if reason and not exact_replacement_dimension(label, edit_quote):
                        errors.append(f'$.image_tasks[{task_id}] dimension label {label!r} {reason}')
                    if label not in instructions:
                        errors.append(f'$.image_tasks[{task_id}] must include dimension label {label!r} in final instructions')
                    if label not in on_image_text:
                        errors.append(f'$.image_tasks[{task_id}] must include dimension label {label!r} in on_image_text')
        for mapping in task.get('content_mappings', []):
            if not isinstance(mapping, dict):
                continue
            output_content = str(mapping.get('output_content', '')).strip()
            if output_content and output_content not in instructions:
                errors.append(f'$.image_tasks[{task_id}] final instructions omit mapped content: {output_content}')
        for mapping in task.get('text_mappings', []):
            if not isinstance(mapping, dict):
                continue
            output_text = str(mapping.get('output_text', '')).strip()
            if output_text and output_text not in instructions:
                errors.append(f'$.image_tasks[{task_id}] final instructions omit on-image text: {output_text}')
        if task_type == 'four_grid':
            scene_cells = task.get('scene_cells')
            if not isinstance(scene_cells, list) or len(scene_cells) != 4:
                errors.append(
                    f'$.image_tasks[{task_id}] four_grid task requires exactly '
                    'four scene_cells'
                )
            else:
                scene_names = []
                for cell in scene_cells:
                    if not isinstance(cell, dict) or not str(cell.get('output_scene', '')).strip():
                        errors.append(f'$.image_tasks[{task_id}] each scene cell requires output_scene')
                        continue
                    scene_names.append(' '.join(words(cell['output_scene'])))
                    title = cell.get('output_text')
                    if not isinstance(title, str) or not title.strip():
                        errors.append(f'$.image_tasks[{task_id}] each scene cell requires a non-empty output_text title')
                    elif title.strip() not in on_image_text:
                        errors.append(f'$.image_tasks[{task_id}] on_image_text omits four-grid title: {title.strip()}')
                    for field in ('output_scene', 'output_text'):
                        value = str(cell.get(field, '')).strip()
                        if value and value not in instructions:
                            errors.append(
                                f'$.image_tasks[{task_id}] final instructions omit '
                                f'four-grid {field}: {value}'
                            )
                if len(scene_names) == 4 and len(set(scene_names)) != 4:
                    errors.append(f'$.image_tasks[{task_id}] four_grid scene_cells must describe four distinct scenes')

    main_covered = set()
    for task_id, task in tasks.items():
        if task.get('type') != 'main_image':
            continue
        if task.get('main_style') not in MAIN_STYLES:
            errors.append(
                f'$.image_tasks[{task_id}] main_style must be one of: '
                + ', '.join(sorted(MAIN_STYLES))
            )
        if not str(task.get('main_style_reason', '')).strip():
            errors.append(f'$.image_tasks[{task_id}] requires main_style_reason')
        product_ids = task.get('product_ids', [])
        expected_images = {
            product_images[item] for item in product_ids if item in product_images
        }
        actual_images = {
            str(item).strip() for item in task.get('product_image_ids', [])
            if str(item).strip()
        }
        if actual_images != expected_images:
            errors.append(
                f'$.image_tasks[{task_id}] main image product_image_ids must exactly '
                'match 产品内容 images for its products'
            )
        identity_lock = task.get('identity_lock')
        if not isinstance(identity_lock, dict):
            errors.append(f'$.image_tasks[{task_id}] main image requires identity_lock')
        else:
            missing = [
                field for field in IDENTITY_LOCK_FIELDS
                if not str(identity_lock.get(field, '')).strip()
            ]
            if missing:
                errors.append(
                    f'$.image_tasks[{task_id}] identity_lock omits: '
                    + ', '.join(missing)
                )
        if str(task.get('on_image_text', '')).strip():
            errors.append(f'$.image_tasks[{task_id}] main image must have no text')
        main_covered.update(item for item in product_ids if item in product_images)
    for task_id in single_edits:
        main_covered.update(tasks[task_id]['product_ids'])
    missing_main = sorted(set(product_images) - main_covered)
    if missing_main:
        errors.append(
            '$.image_tasks has no main_image task for products: ' + ', '.join(missing_main)
        )

    # primary_reference retains the first inventory for storage compatibility only.
    primary = image_brief.get('primary_reference')
    additional = image_brief.get('additional_references', [])
    if not isinstance(additional, list):
        errors.append('$.additional_references must be a list')
        return
    references = ([] if primary is None else [('$.primary_reference', primary)]) + [
        (f'$.additional_references[{i}]', ref) for i, ref in enumerate(additional)
    ]
    seen_images = {}
    for ref_path, reference in references:
        if not isinstance(reference, dict) or not str(reference.get('asin', '')).strip():
            errors.append(f'{ref_path}.asin is required')
            continue
        status = reference.get('coverage_status')
        if status not in ('complete', 'partial', 'failed'):
            errors.append(f'{ref_path}.coverage_status must be complete, partial, or failed')
        if status in ('partial', 'failed') and not str(reference.get('coverage_note', '')).strip():
            errors.append(f'{ref_path}.coverage_note must describe missing coverage or failure')
        images = reference.get('images')
        if not isinstance(images, list):
            errors.append(f'{ref_path}.images must be a list')
            continue
        if status in ('complete', 'partial') and not images:
            errors.append(f'{ref_path}.images cannot be empty for readable coverage')
        if status == 'failed':
            errors.append(f'{ref_path} failed gallery must be recovered before delivery')
        for index, source in enumerate(images):
            path = f'{ref_path}.images[{index}]'
            if not isinstance(source, dict):
                errors.append(f'{path} must be an object')
                continue
            image_id = str(source.get('id', '')).strip()
            if not image_id or image_id in seen_images:
                errors.append(f'{path}.id is missing or duplicated')
                continue
            seen_images[image_id] = (reference, source)
            task_ids = source.get('mapped_task_ids', [])
            omitted = str(source.get('omitted_reason', '')).strip()
            if bool(task_ids) == bool(omitted):
                errors.append(f'{path} requires mapped_task_ids or a specific omitted_reason')
                continue
            if omitted:
                continue
            if not _non_empty_strings(task_ids) or any(item not in tasks for item in task_ids):
                errors.append(f'{path}.mapped_task_ids must cite existing tasks')
                continue
            omitted_elements = source.get('omitted_elements', [])
            if not isinstance(omitted_elements, list):
                errors.append(f'{path}.omitted_elements must be a list')
                omitted_elements = []
            exclusions = {'content': set(), 'text': set(), 'scene': set()}
            for item in omitted_elements:
                if (not isinstance(item, dict) or item.get('kind') not in exclusions
                        or not str(item.get('value', '')).strip() or not str(item.get('reason', '')).strip()):
                    errors.append(f'{path}.omitted_elements require kind, value and reason')
                    continue
                exclusions[item['kind']].add(item['value'])
            # Omitting a source cell also omits its label when repeated in text_elements.
            scene_labels_omitted = {
                str(cell.get('source_text', '')).strip()
                for cell in source.get('scene_cells', []) if isinstance(cell, dict)
                and cell.get('source_scene') in exclusions['scene']
            }
            for field, source_key, kind, message in (
                    ('content_mappings', 'content_elements', 'content', 'content'),
                    ('text_mappings', 'text_elements', 'text', 'detail text')):
                elements = source.get(source_key, [])
                if not isinstance(elements, list) or (elements and not _non_empty_strings(elements)):
                    errors.append(f'{path}.{source_key} must contain non-empty strings')
                    continue
                mapped = _mapping_sources(tasks, task_ids, field, image_id)
                if exclusions[kind] - set(elements):
                    errors.append(f'{path} has exclusions for unknown {kind}')
                if exclusions[kind] & mapped:
                    errors.append(f'{path} {kind} cannot be both mapped and omitted')
                omitted_values = exclusions[kind] | (scene_labels_omitted if kind == 'text' else set())
                missing = [item for item in elements if item not in mapped | omitted_values]
                if missing:
                    errors.append(f'{path} has unmapped {message}: ' + ', '.join(missing))
            if source.get('role') == 'four_grid':
                cells = source.get('scene_cells', [])
                if not isinstance(cells, list) or len(cells) != 4:
                    errors.append(f'{path} four_grid must record exactly four scene_cells')
                    continue
                target_cells = [cell for task_id in task_ids for cell in tasks[task_id].get('scene_cells', [])
                                if isinstance(cell, dict) and cell.get('source_image_id') == image_id]
                known_scenes = {cell.get('source_scene') for cell in cells if isinstance(cell, dict)}
                if exclusions['scene'] - known_scenes:
                    errors.append(f'{path} has exclusions for unknown scene')
                for cell_index, cell in enumerate(cells):
                    if not isinstance(cell, dict) or not str(cell.get('source_scene', '')).strip():
                        errors.append(f'{path}.scene_cells[{cell_index}] requires source_scene')
                        continue
                    scene, label = cell['source_scene'], str(cell.get('source_text', '')).strip()
                    match = next((item for item in target_cells if item.get('source_scene') == scene
                                  and item.get('source_text', '') == label), None)
                    if scene in exclusions['scene']:
                        if match:
                            errors.append(f'{path} scene cannot be both mapped and omitted: {scene}')
                        continue
                    if not match or not str(match.get('output_scene', '')).strip() or (label and not str(match.get('output_text', '')).strip()):
                        errors.append(f'{path}.scene_cells[{cell_index}] is missing a complete output scene/text mapping')

    validate_omitted_images(seen_images, errors)

    schema_version = image_brief.get('schema_version', 1)
    if schema_version not in (1, 2, 3, 4):
        errors.append('$.schema_version must be 1, 2, 3 or 4')
    if schema_version in (2, 3, 4):
        for task_id, task in tasks.items():
            embedded = task.get('reference_images', task.get('embedded_reference_paths', []))
            if not isinstance(embedded, list):
                continue  # Existing reference_images error already covers this.
            if not embedded:
                if not str(task.get('reference_gap_reason', '')).strip():
                    errors.append(
                        f'$.image_tasks[{task_id}] requires reference_gap_reason '
                        'when no visual reference is embedded'
                    )
                continue
            anchor = task.get('visual_anchor')
            if not isinstance(anchor, dict):
                errors.append(f'$.image_tasks[{task_id}] requires visual_anchor')
                continue
            source_id = str(anchor.get('source_image_id', '')).strip()
            _, source = seen_images.get(source_id, ({}, {}))
            slot = anchor.get('reference_slot')
            valid_slot = type(slot) is int and 1 <= slot <= len(embedded)
            own_images = image_brief.get('own_images', [])
            own = [item for item in own_images if isinstance(item, dict) and item.get('id') == source_id] if isinstance(own_images, list) else []
            if own:
                own_source = own[0]
                asset = own_source.get('asset')
                mapped = own_source.get('mapped_task_ids')
                if (source or len(own) != 1 or not source_id or not own_source.get('source')
                        or not isinstance(mapped, list) or task_id not in mapped
                        or not isinstance(asset, str) or not asset or not valid_slot
                        or not isinstance(embedded[slot - 1], str)
                        or Path(embedded[slot - 1]).name != asset):
                    errors.append(f'$.image_tasks[{task_id}].visual_anchor must match its mapped own image and embedded slot')
            elif not source or task_id not in source.get('mapped_task_ids', []):
                errors.append(f'$.image_tasks[{task_id}].visual_anchor.source_image_id must cite a source mapped to this task')
            if not valid_slot:
                errors.append(f'$.image_tasks[{task_id}].visual_anchor.reference_slot must identify an embedded reference image')
            instructions = str(task.get('instructions', ''))
            for field in (('retained_layout', 'retained_density', 'replacements') if schema_version == 2 else ()):
                value = str(anchor.get(field, '')).strip()
                if not value or value not in instructions:
                    errors.append(
                        f'$.image_tasks[{task_id}].visual_anchor.{field} '
                        'must appear in final instructions'
                    )
            supplement = str(anchor.get('supplement', '')).strip()
            if supplement and supplement not in instructions:
                errors.append(
                    f'$.image_tasks[{task_id}].visual_anchor.supplement '
                    'must appear in final instructions'
                )

    if schema_version in (3, 4):
        for task_id, task in tasks.items():
            context = f'$.image_tasks[{task_id}]'
            instructions = str(task.get('instructions', ''))
            composition = task.get('composition')
            if not isinstance(composition, dict):
                errors.append(f'{context} requires composition with a final integrated design')
                composition = {}
            if not str(composition.get('optimizations', '')).strip():
                errors.append(f'{context}.composition.optimizations is required for internal design notes')
            # Older v3 packages remain readable; new plans document these four
            # decisions and must carry them through to the actual Excel brief.
            if 'visual_design' in composition:
                design = composition['visual_design']
                if not isinstance(design, dict):
                    errors.append(f'{context}.composition.visual_design must be an object')
                else:
                    for field in ('background', 'palette', 'typography', 'labels'):
                        value = design.get(field)
                        if not isinstance(value, str) or not value.strip() or value not in instructions:
                            errors.append(
                                f'{context}.composition.visual_design.{field} '
                                'must be non-empty and appear in final instructions'
                            )
            for field in ('final_layout', 'replacements'):
                value = str(composition.get(field, '')).strip()
                if not value or value not in instructions:
                    errors.append(f'{context}.composition.{field} must appear in final instructions')
            for field in ('content_mappings', 'text_mappings'):
                for mapping in task.get(field, []):
                    if not isinstance(mapping, dict):
                        continue  # Existing mapping validation reports invalid entries.
                    placement = str(mapping.get('placement', '')).strip()
                    if not placement or placement not in instructions:
                        errors.append(f'{context}.{field}.placement must appear in final instructions')
            for field, content_key in (('own_content_mappings', 'output_content'),
                                       ('product_claim_sources', 'claim')):
                entries = task.get(field)
                if not isinstance(entries, list):
                    errors.append(f'{context}.{field} must be a list (empty when not applicable)')
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        errors.append(f'{context}.{field} entries must be objects')
                        continue
                    content = str(entry.get(content_key, '')).strip()
                    if not content or content not in instructions or not str(entry.get('source_ref', '')).strip():
                        errors.append(f'{context}.{field} needs final content and an actual product source_ref')
                    if field == 'own_content_mappings':
                        placement = str(entry.get('placement', '')).strip()
                        if not placement or placement not in instructions:
                            errors.append(f'{context}.{field}.placement must appear in final instructions')

    for product_id, (image_source, source_ref) in product_image_sources.items():
        if image_source not in ('confirmed_reference_main', 'first_reference_main'):
            continue
        reference, source = seen_images.get(product_images[product_id], ({}, {}))
        if source.get('role') != 'main':
            errors.append(f'$.products[{product_id}] {image_source} image must match a recorded reference main image')
        elif str(reference.get('asin', '')).upper() not in source_ref.upper():
            errors.append(f'$.products[{product_id}] reference source_ref must cite its ASIN')

    # Enforce source identity as well as matching source strings across all links.
    for task_id, task in tasks.items():
        for field in ('content_mappings', 'text_mappings', 'scene_cells'):
            for mapping in task.get(field, []):
                if not isinstance(mapping, dict):
                    errors.append(f'$.image_tasks[{task_id}].{field} entries must be objects')
                    continue
                if field == 'scene_cells' and not mapping.get('source_scene'):
                    continue  # An original scene may have no competitor source.
                image_id = mapping.get('source_image_id')
                _, source = seen_images.get(image_id, ({}, {}))
                if not source or task_id not in source.get('mapped_task_ids', []):
                    errors.append(f'$.image_tasks[{task_id}].{field} requires a mapped source_image_id')
                if field == 'scene_cells':
                    for key in ('output_scene', 'output_text'):
                        value = str(mapping.get(key, '')).strip()
                        if value and value not in str(task.get('instructions', '')):
                            errors.append(f'$.image_tasks[{task_id}] final instructions omit scene {key}: {value}')


def validate_output_groups(image_brief, errors):
    """Check explicit outputs independently of layout rows and product coverage."""
    seen = set()
    for index, task in enumerate(image_brief.get('image_tasks', [])):
        if not isinstance(task, dict):
            continue  # The visual contract reports malformed task entries.
        products = task.get('product_ids', [])
        if not _non_empty_strings(products):
            continue
        groups = task.get('output_groups')
        required = image_brief.get('schema_version') in (3, 4) and len(products) > 1
        if groups is None and not required and 'output_count' not in task:
            continue  # Single-product and legacy packages remain readable.
        path = f'$.image_tasks[{index}]'
        if not isinstance(groups, list) or not groups:
            errors.append(f'{path}.output_groups must explicitly list independent outputs')
            continue
        count = task.get('output_count')
        if type(count) is not int or count != len(groups):
            errors.append(f'{path}.output_count must equal the number of output_groups')
        covered = []
        for group in groups:
            if not isinstance(group, dict):
                errors.append(f'{path}.output_groups entries must be objects')
                continue
            gid = group.get('id')
            if not isinstance(gid, str) or not gid.strip() or gid in seen:
                errors.append(f'{path}.output_groups id must be non-empty and globally unique')
            else:
                seen.add(gid)
            ids = group.get('product_ids')
            if not _non_empty_strings(ids):
                errors.append(f'{path}.output_groups product_ids must be non-empty')
                continue
            covered.extend(ids)
            replacement = group.get('replacements')
            if not isinstance(replacement, str) or not replacement.strip() or replacement not in str(task.get('instructions', '')):
                errors.append(f'{path}.output_groups replacements must appear in final instructions')
            if len(ids) > 1 and (not isinstance(group.get('shared_reason'), str) or not group['shared_reason'].strip()):
                errors.append(f'{path}.output_groups shared output requires shared_reason')
        if sorted(covered) != sorted(products) or len(set(covered)) != len(covered):
            errors.append(f'{path}.output_groups must cover each product exactly once')


def validate(image_brief, *, edit_sheet=False, require_plan=False):
    errors, warnings = [], []
    image_strings = list(walk_strings(image_brief))

    validate_visual_contract(image_brief, errors, edit_sheet=edit_sheet, require_plan=require_plan)
    validate_output_groups(image_brief, errors)

    for path, value in image_strings:
        if COPY_FIELD_STRUCTURE.search(value):
            errors.append(
                f'{path} uses keyword or bullet field structure to drive an image task'
            )
        key = path.rsplit('.', 1)[-1]
        if key in IMAGE_TEXT_KEYS and len(words(value)) > 6:
            warnings.append(
                f'{path} has more than 6 words; default image text should be 1-3 words '
                'or necessary numeric labels'
            )

    return {
        'ready_for_delivery': not errors,
        'errors': errors,
        'warnings': warnings,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('image_brief_package', type=Path)
    parser.add_argument('--allow-legacy', action='store_true', help='Inspect a historical brief without requiring a new gallery plan')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--research', type=Path, help='Existing crawler competitors.json with snapshot and images')
    parser.add_argument('--input', dest='inputs', type=Path, action='append', help='Original prompt or workbook for standalone runs')
    args = parser.parse_args()

    image_brief = json.loads(args.image_brief_package.read_text(encoding='utf-8'))
    from uploaded_edits import uploaded_edits
    edit_sheet = not args.research and not args.inputs and uploaded_edits(args.image_brief_package, image_brief)
    result = validate(image_brief, edit_sheet=edit_sheet, require_plan=not args.allow_legacy)
    if image_brief.get('schema_version') != 4 and not args.allow_legacy:
        result['errors'].append('New image briefs require schema_version=4; use --allow-legacy for historical review')
    from gallery_review import gallery_errors
    if not edit_sheet:
        result['errors'].extend(gallery_errors(args.image_brief_package, image_brief, args.research, args.inputs, uploaded_final_scene))
    result['ready_for_delivery'] = not result['errors']
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + '\n', encoding='utf-8')
    print(payload)
    raise SystemExit(0 if result['ready_for_delivery'] else 1)


if __name__ == '__main__':
    main()
