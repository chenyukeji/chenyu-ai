import json
import runpy
from pathlib import Path

from openpyxl import Workbook

SCRIPTS = Path(__file__).resolve().parents[1]/'plugins/chenyu-yunying/skills/chenyu-zuotuyaoqiu/scripts'
uploaded_edits = runpy.run_path(str(SCRIPTS/'uploaded_edits.py'))['uploaded_edits']


def test_only_verified_current_edits_follow_sheet(tmp_path):
    quote = '用提供的两张图片改图即可'
    path = tmp_path/'internal/image-brief-package.json'
    media = path.parent/'table-media'
    media.mkdir(parents=True)
    inputs = tmp_path/'in'
    inputs.mkdir()
    book = Workbook()
    book.active.title = 'P图要求'
    tasks, own, uploads = [], [], []
    for i, instruction in enumerate(('保留主图', '展示三包数量'), 1):
        name = f'references_002_00{i}.jpg'
        uploads.append({'input': name})
        for folder in (inputs, media):
            (folder/name).write_bytes(name.encode())
        key = f'photo{i}'
        own.append(dict(id=key, asset=name, source='in/'+name, mapped_task_ids=[key]))
        book.active.append([None, key])
        book.active.append([None, instruction])
        tasks.append(dict(id=key, type='main_image' if i == 1 else 'detail',
                          source_ref=f'in/brief.xlsx#P图要求!B{2*i}', source_brief=instruction,
                          reference_images=[name], visual_anchor=dict(reference_slot=1, source_image_id=key)))
    book.save(inputs/'brief.xlsx')
    prompt = tmp_path/'prompt.txt'
    history = '原始任务要求：\n'+quote+'\n历史资料与本次新增附件：\n'+json.dumps(dict(references=uploads))
    current = history+'\n\n本次调整要求：\n'+quote
    prompt.write_text(current+'\n\n先读取原始需求及历史修改要求，核对原图')
    package = dict(schema_version=4, scope_instruction=quote, image_tasks=tasks, own_images=own,
                   products=[dict(image_count=2, image_count_instruction=quote)])
    assert uploaded_edits(path, package)
    assert not uploaded_edits(path, dict(package, primary_reference={'url': 'https://example.com/'}))
    assert not uploaded_edits(path, dict(package, image_tasks=tasks[:1]))
    assert not uploaded_edits(path, dict(package, image_tasks=[tasks[0], dict(tasks[1], source_brief='附加场景')]))
    prompt.write_text(history+'\n\n本次调整要求：\n请参考竞品链接作图')
    assert not uploaded_edits(path, package)
    prompt.write_text(current)
    (media/name).write_bytes(b'x'*len(name))
    assert not uploaded_edits(path, package)
    (media/name).unlink()
    assert not uploaded_edits(path, package)
