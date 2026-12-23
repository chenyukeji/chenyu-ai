import copy
import importlib.util
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / 'plugins/chenyu-yunying/skills/chenyu-zuotuyaoqiu/scripts/'
    / 'validate_image_brief_boundaries.py'
)
SPEC = importlib.util.spec_from_file_location('validate_image_brief_boundaries', SCRIPT)
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def package():
    data = {
        'products': [
            {'id': 'V1', 'image_count': 6, 'image_count_instruction': '用户要求本产品出6张',
             'product_content_image_id': 'product-v1',
             'product_content_image_source': 'own_main',
             'product_content_image_source_ref': 'development workbook embedded image B2',
             'own_main_image_id': 'product-v1', 'supplier_image_id': ''}
        ],
        'primary_reference': {
            'asin': 'B012345678',
            'images': [
                {
                    'id': 'source-main', 'role': 'main',
                    'content_elements': ['white background arrangement'],
                    'text_elements': [], 'mapped_task_ids': ['T1'],
                },
                {
                    'id': 'source-detail', 'role': 'detail',
                    'content_elements': ['close-up filter layers'],
                    'text_elements': ['Activated Carbon Layer'],
                    'mapped_task_ids': ['T2'],
                },
                {
                    'id': 'source-scenes', 'role': 'four_grid',
                    'content_elements': ['four use scenes'],
                    'text_elements': [], 'mapped_task_ids': ['T5'],
                    'scene_cells': [
                        {'source_scene': 'kitchen', 'source_text': 'Kitchen'},
                        {'source_scene': 'office', 'source_text': 'Office'},
                        {'source_scene': 'travel', 'source_text': 'Travel'},
                        {'source_scene': 'bedroom', 'source_text': 'Bedroom'},
                    ],
                },
            ],
        },
        'additional_references': [],
        'image_tasks': [
            {
                'id': 'T1', 'type': 'main_image', 'product_ids': ['V1'],
                'product_image_ids': ['product-v1'], 'on_image_text': '',
                'main_style': 'clean_white',
                'main_style_reason': '产品轮廓在白底缩略图里清楚可辨',
                'instructions': '纯白背景，完整展示售卖产品，主体居中。',
                'identity_lock': {
                    'shape_structure': '与产品内容图片完全一致',
                    'color_pattern': '与产品内容图片完全一致',
                    'quantity_components': '与产品内容图片完全一致',
                    'accessories_packaging': '与产品内容图片完全一致',
                },
                'content_mappings': [
                    {'source_content': 'white background arrangement',
                     'output_content': '纯白背景，完整展示售卖产品'}
                ],
                'text_mappings': [], 'scene_cells': [],
            },
            {
                'id': 'T2', 'type': 'closeup_scene', 'product_ids': ['V1'],
                'scene_mode': '厨房环境局部虚化，产品近照为主体',
                'instructions': '放大过滤层结构，标签写 Activated Carbon Layer。',
                'content_mappings': [
                    {'source_content': 'close-up filter layers',
                     'output_content': '放大过滤层结构'}
                ],
                'text_mappings': [
                    {'source_text': 'Activated Carbon Layer',
                     'output_text': 'Activated Carbon Layer'}
                ],
                'scene_cells': [],
            },
            {
                'id': 'T3', 'type': 'size', 'product_ids': ['V1'],
                'dimension_labels': ['9.5 cm / 3.74 in', '4.5 cm / 1.77 in', '0.9 cm / 0.35 in'],
                'on_image_text': 'Product Size；9.5 cm / 3.74 in；4.5 cm / 1.77 in；0.9 cm / 0.35 in',
                'supporting_visual': {'kind': 'detail', 'description': '边缘接口纹理局部',
                                      'source_ref': 'V1 original close-up'},
                'instructions': '顶部写 Product Size；标注三个测量方向：9.5 cm / 3.74 in、4.5 cm / 1.77 in、0.9 cm / 0.35 in；角落展示边缘接口纹理局部。',
                'content_mappings': [], 'text_mappings': [], 'scene_cells': [],
            },
            {
                'id': 'T-M1', 'type': 'feature', 'product_ids': ['V1'],
                'instructions': '依据竞品细节内容，展示本品已确认的滤层结构。',
                'content_mappings': [], 'text_mappings': [], 'scene_cells': [],
            },
            {
                'id': 'T4', 'type': 'key_scene', 'product_ids': ['V1'],
                'scene_mode': '冰箱冷藏室中的核心使用场景',
                'instructions': '用单一核心场景突出产品的实际使用位置。',
                'content_mappings': [], 'text_mappings': [], 'scene_cells': [],
            },
            {
                'id': 'T5', 'type': 'four_grid', 'product_ids': ['V1'],
                'on_image_text': 'Kitchen；Office；Travel；Bedroom',
                'instructions': '四格分别展示厨房、办公室、旅行和卧室场景，每格写 Kitchen、Office、Travel、Bedroom。',
                'content_mappings': [
                    {'source_content': 'four use scenes',
                     'output_content': '厨房、办公室、旅行和卧室场景'}
                ],
                'text_mappings': [],
                'scene_cells': [
                    {'source_scene': 'kitchen', 'source_text': 'Kitchen',
                     'output_scene': '厨房', 'output_text': 'Kitchen'},
                    {'source_scene': 'office', 'source_text': 'Office',
                     'output_scene': '办公室', 'output_text': 'Office'},
                    {'source_scene': 'travel', 'source_text': 'Travel',
                     'output_scene': '旅行', 'output_text': 'Travel'},
                    {'source_scene': 'bedroom', 'source_text': 'Bedroom',
                     'output_scene': '卧室', 'output_text': 'Bedroom'},
                ],
            },
        ],
    }

    data['products'][0]['visual_direction'] = '白底配灰绿标题，左侧主体右侧信息，柔光展现表面，统一短标签层级。'
    data['primary_reference']['coverage_status'] = 'complete'
    image_contents = [
        '外形与售卖件数',
        '过滤层的组成',
        '三个测量方向及接口位置',
        '安装动作顺序',
        '冷藏室内的放置位置',
        '四种不同环境的用途',
    ]
    for task, information in zip(data['image_tasks'], image_contents):
        task['new_information'] = information
        task.setdefault('on_image_text', '')
        for field in ('content_mappings', 'text_mappings'):
            for mapping in task[field]:
                mapping['source_image_id'] = {'T1': 'source-main', 'T2': 'source-detail', 'T5': 'source-scenes'}[task['id']]
        for cell in task.get('scene_cells', []):
            cell['source_image_id'] = 'source-scenes'
    data['image_tasks'][3]['type'] = 'process'
    data['image_tasks'][3]['instructions'] = '分步展示放置产品的动作顺序。'
    data['image_tasks'][2]['dimension_source'] = {'kind': 'development', 'source_ref': '开发资料 V1 三方向尺寸'}
    data['image_tasks'][2]['supporting_visual']['dimension_relevance'] = '接口定位帮助理解测量起点'
    return data


def test_dynamic_six_task_plan_is_valid():
    data = package()
    assert all('buyer_question' not in task for task in data['image_tasks'])
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']


def test_unspecified_image_count_defaults_to_seven():
    data = package()
    data['products'][0].pop('image_count')
    data['products'][0].pop('image_count_instruction')
    errors = VALIDATOR.validate(data)['errors']
    assert any('must contain 7 tasks for product V1; found 6' in e for e in errors)
    data['image_tasks'].insert(-1, {
        'id': 'T7', 'type': 'packaging', 'product_ids': ['V1'],
        'new_information': '已确认包装内的配件清单',
        'instructions': '按真实清单展示包装内含物；上图文字：无文字。',
        'on_image_text': '', 'content_mappings': [], 'text_mappings': [],
    })
    assert VALIDATOR.validate(data)['ready_for_delivery']
    data['products'][0]['image_count'] = 7
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_user_can_choose_counts_outside_old_six_to_eight_range():
    for count in (5, 9):
        data = package()
        data['products'][0]['image_count'] = count
        data['products'][0]['image_count_instruction'] = f'本次只制作{count}张'
        if count == 5:
            data['image_tasks'].pop(3)
        else:
            for index in range(3):
                data['image_tasks'].insert(-1, {
                    'id': f'EXTRA{index}', 'type': 'detail', 'product_ids': ['V1'],
                    'new_information': f'不同细节{index}',
                    'instructions': f'展示有依据的细节{index}',
                    'content_mappings': [], 'text_mappings': [],
                })
        result = VALIDATOR.validate(data)
        assert result['ready_for_delivery'], result['errors']


def test_custom_count_needs_user_instruction_and_integer():
    for instruction in (None, '', '   ', 6):
        data = package()
        data['products'][0]['image_count_instruction'] = instruction
        assert any('non-default image_count requires' in e
                   for e in VALIDATOR.validate(data)['errors'])
    for count in (True, '6', 6.0, 0, -1, None):
        data = package()
        data['products'][0]['image_count'] = count
        assert any('image_count must be a positive integer' in e
                   for e in VALIDATOR.validate(data)['errors'])



def test_v2_requires_a_mapped_visual_anchor_and_preserved_density():
    data = package()
    data['schema_version'] = 2
    for task in data['image_tasks'][1:]:
        task['reference_gap_reason'] = '本单元测试未嵌入该任务参考图'
    main = data['image_tasks'][0]
    main['reference_images'] = ['/tmp/visually-inspected-reference.jpg']
    main['visual_anchor'] = {
        'source_image_id': 'source-main',
        'reference_slot': 1,
        'retained_layout': '保留参考图片1的完整产品居中构图',
        'retained_density': '保持商品占据画面主要区域',
        'replacements': '替换为本品外观',
        'supplement': '',
    }
    main['instructions'] += (
        '保留参考图片1的完整产品居中构图；保持商品占据画面主要区域；替换为本品外观。'
    )
    assert VALIDATOR.validate(data)['ready_for_delivery']

    del main['visual_anchor']['retained_density']
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('visual_anchor.retained_density' in error for error in result['errors'])

    main['visual_anchor']['retained_density'] = '保持商品占据画面主要区域'
    main['visual_anchor']['source_image_id'] = 'missing-image'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('visual_anchor.source_image_id' in error for error in result['errors'])


def test_first_link_main_image_is_valid_fallback_with_source_trace():
    data = package()
    product = data['products'][0]
    product['own_main_image_id'] = ''
    product['supplier_image_id'] = ''
    product['product_content_image_id'] = 'source-main'
    product['product_content_image_source'] = 'first_reference_main'
    product['matching_basis'] = '采购资料确认同款及当前规格'
    product['product_content_image_source_ref'] = 'B012345678 main image'
    data['image_tasks'][0]['product_image_ids'] = ['source-main']
    assert VALIDATOR.validate(data)['ready_for_delivery']

    product['product_content_image_id'] = 'source-detail'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('first_reference_main image must match' in item
               for item in result['errors'])


def test_supplier_image_takes_priority_when_own_main_is_absent():
    data = package()
    product = data['products'][0]
    product['own_main_image_id'] = ''
    product['supplier_image_id'] = 'supplier-v1'
    product['product_content_image_id'] = 'supplier-v1'
    product['product_content_image_source'] = 'supplier'
    product['product_content_image_source_ref'] = 'supplier listing / V1 variant image'
    data['image_tasks'][0]['product_image_ids'] = ['supplier-v1']
    assert VALIDATOR.validate(data)['ready_for_delivery']

    product['product_content_image_source'] = 'first_reference_main'
    result = VALIDATOR.validate(data)
    assert any('must choose image source in' in item for item in result['errors'])


def test_product_image_source_is_required():
    data = package()
    del data['products'][0]['product_content_image_source']
    data['products'][0]['product_content_image_source_ref'] = ''
    result = VALIDATOR.validate(data)
    assert any('product_content_image_source must be' in item for item in result['errors'])
    assert any('product_content_image_source_ref is required' in item
               for item in result['errors'])



def test_size_requires_verifiable_data_for_the_same_product():
    data = package()
    size = data['image_tasks'][2]
    size['dimension_source'] = {
        'kind': 'user_adopted_primary_reference',
        'source_ref': 'B012345678 bullet_3',
        'user_instruction': '未填写的尺寸参考第一条链接',
    }
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('requires a traceable dimension_source for this product' in error
               for error in result['errors'])

    size['dimension_source'] = {
        'kind': 'confirmed_same_product',
        'source_ref': '供应商规格表 A1，同一 SKU 外沿测量',
    }
    assert any('requires matching_basis' in error for error in VALIDATOR.validate(data)['errors'])
    size['dimension_source']['matching_basis'] = '采购记录的同一 SKU、规格、测量起止点'
    assert VALIDATOR.validate(data)['ready_for_delivery']

    size['dimension_source'] = {
        'kind': 'development',
        'source_ref': '开发资料注明此尺寸尚缺',
        'status': 'missing',
    }
    assert any('requires a traceable dimension_source' in error
               for error in VALIDATOR.validate(data)['errors'])


def test_main_image_requires_a_valid_visual_choice():
    data = package()
    data['image_tasks'][0]['main_style'] = 'scene_hero'
    data['image_tasks'][0]['main_style_reason'] = '桌旗垂落场景展示材质与使用效果'
    assert VALIDATOR.validate(data)['ready_for_delivery']

    data['image_tasks'][0]['main_style'] = 'unsupported'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('main_style' in error for error in result['errors'])

    data['image_tasks'][0]['main_style'] = 'scene_hero'
    data['image_tasks'][0]['main_style_reason'] = ''
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('main_style_reason' in error for error in result['errors'])


def test_main_image_must_use_exact_product_content_image_and_identity_lock():
    data = package()
    main = data['image_tasks'][0]
    main['product_image_ids'] = ['source-main']
    del main['identity_lock']['quantity_components']
    data['primary_reference']['images'][0]['mapped_task_ids'] = ['T2']
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('must exactly match 产品内容 images' in item for item in result['errors'])
    assert any('identity_lock omits: quantity_components' in item
               for item in result['errors'])


def test_detail_text_and_four_grid_scene_text_cannot_be_dropped():
    data = package()
    data['image_tasks'][1]['text_mappings'] = []
    data['image_tasks'][5]['scene_cells'][3]['output_text'] = ''
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('unmapped detail text: Activated Carbon Layer' in item
               for item in result['errors'])
    assert any('missing a complete output scene/text mapping' in item
               for item in result['errors'])


def test_execution_instructions_explain_each_embedded_reference():
    data = package()
    task = data['image_tasks'][1]
    task['reference_images'] = ['filter.jpg', 'lighting.jpg']
    task['instructions'] += ' 参考图片1的过滤层展示方式；参考图片2的局部柔光，按本品层数与结构调整。'
    assert VALIDATOR.validate(data)['ready_for_delivery']
    task['instructions'] = task['instructions'].replace('参考图片2', '第二个来源')
    assert any('missing usage for embedded reference 2' in e for e in VALIDATOR.validate(data)['errors'])
    task['instructions'] += ' 参考图片3的背景。'
    assert any('cites non-embedded reference 3' in e for e in VALIDATOR.validate(data)['errors'])


def test_legacy_embedded_reference_paths_also_require_usage():
    data = package()
    task = data['image_tasks'][1]
    task['embedded_reference_paths'] = ['filter.jpg']
    assert any('missing usage for embedded reference 1' in e for e in VALIDATOR.validate(data)['errors'])
    task['instructions'] += ' 参考图片1用于展示过滤层结构，层数按本品调整。'
    assert VALIDATOR.validate(data)['ready_for_delivery']
    task['embedded_reference_paths'] = []
    assert any('cites non-embedded reference 1' in e for e in VALIDATOR.validate(data)['errors'])


def test_explicit_image_count_is_required_per_product():
    data = package()
    assert VALIDATOR.validate(data)['ready_for_delivery']

    five_tasks = copy.deepcopy(data)
    five_tasks['image_tasks'].pop(3)
    result = VALIDATOR.validate(five_tasks)
    assert not result['ready_for_delivery']
    assert any('must contain 6 tasks for product V1; found 5' in item
               for item in result['errors'])

    for task_id, task_type in [('T-M2', 'process'), ('T-M3', 'detail')]:
        data['image_tasks'].insert(-2, {
            'id': task_id, 'type': task_type, 'product_ids': ['V1'],
            'instructions': '展示有依据的独立信息。',
            'new_information': task_id + ' 新增信息',
            'content_mappings': [], 'text_mappings': [], 'scene_cells': [],
        })
    data['products'][0]['image_count'] = 8
    data['products'][0]['image_count_instruction'] = '用户调整为8张'
    assert VALIDATOR.validate(data)['ready_for_delivery']

    data['image_tasks'].insert(-2, {
        'id': 'T-M4', 'type': 'advantage', 'product_ids': ['V1'],
        'instructions': '增加第四张中间优势图。',
        'content_mappings': [], 'text_mappings': [], 'scene_cells': [],
    })
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('must contain 8 tasks for product V1; found 9' in item
               for item in result['errors'])


def test_required_scene_and_size_metadata_cannot_be_missing():
    data = package()
    data['image_tasks'][1]['scene_mode'] = ''
    data['image_tasks'][2]['dimension_labels'] = []
    data['image_tasks'][4]['scene_mode'] = ''
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('closeup_scene requires scene_mode' in item for item in result['errors'])
    assert any('size task requires dimension_labels' in item for item in result['errors'])
    assert any('key_scene requires scene_mode' in item for item in result['errors'])


def test_size_labels_require_both_units_and_correct_conversion():
    data = package()
    data['image_tasks'][2]['dimension_labels'] = ['45–60 cm']
    result = VALIDATOR.validate(data)
    assert any('must pair one cm value/range' in item for item in result['errors'])
    data['image_tasks'][2]['dimension_labels'] = ['45–60 cm / 20–24 in']
    result = VALIDATOR.validate(data)
    assert any('do not convert using 2.54' in item for item in result['errors'])


def test_competitor_descriptions_can_merge_into_one_final_image():
    data = package()
    data['additional_references'] = [{
        'asin': 'B0OTHER123', 'coverage_status': 'complete',
        'images': [
            {'id': 'fleece-closeup', 'role': 'detail',
             'content_elements': ['fleece interior close-up'],
             'text_elements': ['Warm Fabric'], 'mapped_task_ids': ['T2']},
            {'id': 'stitched-edge', 'role': 'detail',
             'content_elements': ['stitched opening'],
             'text_elements': ['Comfort Fit'], 'mapped_task_ids': ['T2']},
        ],
    }]
    task = data['image_tasks'][1]
    task['content_mappings'].extend([
        {'source_image_id': 'fleece-closeup', 'source_content': 'fleece interior close-up', 'output_content': '本品绒布内里'},
        {'source_image_id': 'stitched-edge', 'source_content': 'stitched opening', 'output_content': '本品缝线开口'},
    ])
    task['text_mappings'].extend([
        {'source_image_id': 'fleece-closeup', 'source_text': 'Warm Fabric', 'output_text': 'Fleece Lining'},
        {'source_image_id': 'stitched-edge', 'source_text': 'Comfort Fit', 'output_text': 'Under Helmet'},
    ])
    task['instructions'] += ' 展示本品绒布内里与本品缝线开口；同一张图加入 Fleece Lining 和 Under Helmet 两个短标签。'
    assert VALIDATOR.validate(data)['ready_for_delivery']
    task['instructions'] = task['instructions'].replace('Under Helmet', '')
    result = VALIDATOR.validate(data)
    assert any('final instructions omit on-image text: Under Helmet' in item
               for item in result['errors'])
    task['instructions'] += ' Under Helmet'
    task['text_mappings'].pop()
    result = VALIDATOR.validate(data)
    assert any('has unmapped detail text: Comfort Fit' in item
               for item in result['errors'])


def test_size_heading_and_labels_must_reach_final_instructions():
    data = package()
    size = data['image_tasks'][2]
    size['instructions'] = size['instructions'].replace('Product Size', '')
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('size heading' in item for item in result['errors'])

    size['instructions'] = package()['image_tasks'][2]['instructions']
    size['on_image_text'] = size['on_image_text'].replace('Product Size', '')
    result = VALIDATOR.validate(data)
    assert any('size heading' in item for item in result['errors'])

    size['on_image_text'] = 'Dimensions；9.5 cm / 3.74 in；4.5 cm / 1.77 in；0.9 cm / 0.35 in'
    size['instructions'] = size['instructions'].replace('Product Size', 'Dimensions')
    size['size_heading'] = 'Dimensions'
    size['size_heading_override_reason'] = 'User explicitly requested Dimensions'
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_mapped_competitor_content_and_scene_copy_must_reach_final_instructions():
    data = package()
    data['image_tasks'][1]['instructions'] = '标签写 Activated Carbon Layer。'
    data['image_tasks'][5]['instructions'] = '四格展示厨房、办公室、旅行和卧室场景。'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('final instructions omit mapped content: 放大过滤层结构' in item
               for item in result['errors'])
    assert any('final instructions omit four-grid output_text: Bedroom' in item
               for item in result['errors'])


def test_size_visual_adds_distinct_evidence_or_explains_pure_size():
    data = package()
    size = data['image_tasks'][2]
    del size['supporting_visual']
    result = VALIDATOR.validate(data)
    assert any('size task requires supporting_visual' in item for item in result['errors'])

    size['supporting_visual'] = {'kind': 'scene', 'description': '厨房台面使用局部',
                                 'source_ref': 'V1 verified use photo',
                                 'dimension_relevance': '展示安装空间与产品尺寸的关系'}
    result = VALIDATOR.validate(data)
    assert any('final instructions omit supporting visual' in item for item in result['errors'])
    size['instructions'] += ' 厨房台面使用局部。'
    assert VALIDATOR.validate(data)['ready_for_delivery']

    data['image_tasks'][4]['instructions'] += ' 厨房台面使用局部。'
    result = VALIDATOR.validate(data)
    assert any('supporting visual repeats task T4' in item for item in result['errors'])

    size['supporting_visual'] = {'kind': 'none'}
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('pure size image requires supporting_visual.user_instruction' in e
               for e in result['errors'])
    size['supporting_visual']['user_instruction'] = '用户明确要求仅展示尺寸，无场景或细节'
    size['instructions'] = size['instructions'].replace(' 厨房台面使用局部。', '')
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_middle_image_order_is_flexible_with_final_grid():
    data = package()
    data['image_tasks'][1], data['image_tasks'][2] = data['image_tasks'][2], data['image_tasks'][1]
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_short_plan_cannot_bypass_count_with_reason():
    data = package()
    data['image_tasks'].pop(3)
    data['products'][0]['task_count_reason'] = '五个独立问题已覆盖'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('must contain 6 tasks for product V1; found 5' in e for e in result['errors'])


def test_last_image_must_be_four_grid_with_distinct_scenes():
    data = package()
    data['image_tasks'][-2], data['image_tasks'][-1] = data['image_tasks'][-1], data['image_tasks'][-2]
    result = VALIDATOR.validate(data)
    assert any('must end with a four_grid scene image' in e for e in result['errors'])

    data = package()
    data['image_tasks'][-1]['scene_cells'][1]['output_scene'] = '厨房'
    result = VALIDATOR.validate(data)
    assert any('must describe four distinct scenes' in e for e in result['errors'])


def test_all_links_have_equal_selection_and_omission_rules():
    data = package()
    primary = data['primary_reference']
    main = primary['images'].pop(0)
    main['id'] = 'better-main'
    data['additional_references'] = [{'asin': 'B0BETTER12', 'coverage_status': 'complete', 'images': [main]}]
    # First link has a poorer main; it is evaluated and omitted.
    primary['images'].insert(0, {'id': 'poor-main', 'role': 'main', 'content_elements': ['白底远景，主体仅占画面一角'],
                                               'omitted_reason': '主体过小，另一来源构图更清楚'})
    data['image_tasks'][0]['content_mappings'][0]['source_image_id'] = 'better-main'
    product = data['products'][0]
    product.update(own_main_image_id='', product_content_image_source='confirmed_reference_main',
                   product_content_image_id='better-main', product_content_image_source_ref='B0BETTER12 当前变体主图',
                   matching_basis='采购确认对应同款同规格')
    data['image_tasks'][0]['product_image_ids'] = ['better-main']
    assert VALIDATOR.validate(data)['ready_for_delivery']
    del product['matching_basis']
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_partial_content_selection_requires_specific_reason():
    data = package()
    source = data['primary_reference']['images'][1]
    source['text_elements'].append('Premium Quality')
    assert not VALIDATOR.validate(data)['ready_for_delivery']
    source['omitted_elements'] = [{'kind': 'text', 'value': 'Premium Quality', 'reason': '泛化品质口号，结构图无法直接证明'}]
    assert VALIDATOR.validate(data)['ready_for_delivery']
    source['omitted_elements'][0]['reason'] = ''
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_source_grid_can_be_reduced_while_final_grid_uses_other_supported_scenes():
    data = package()
    source = data['primary_reference']['images'][2]
    task = data['image_tasks'][5]
    source['text_elements'] = ['Kitchen', 'Office', 'Travel', 'Bedroom']
    task['instructions'] = '四格展示厨房 Kitchen、餐桌 Dining、户外野餐 Picnic、书房 Study 的真实使用场景。'
    task['on_image_text'] = 'Kitchen；Dining；Picnic；Study'
    task['scene_cells'] = [
        {'source_image_id': 'source-scenes', 'source_scene': 'kitchen', 'source_text': 'Kitchen',
         'output_scene': '厨房', 'output_text': 'Kitchen'},
        {'output_scene': '餐桌', 'output_text': 'Dining'},
        {'output_scene': '户外野餐', 'output_text': 'Picnic'},
        {'output_scene': '书房', 'output_text': 'Study'},
    ]
    task['content_mappings'] = []
    source['omitted_elements'] = [
        {'kind': 'content', 'value': 'four use scenes', 'reason': '仅厨房场景可直接借鉴，其余选用本品已确认用途'},
        *[{'kind': 'scene', 'value': name, 'reason': '无本品使用依据'} for name in ('office', 'travel', 'bedroom')],
    ]
    assert VALIDATOR.validate(data)['ready_for_delivery']
    source['omitted_elements'].pop()
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_matching_words_from_another_source_do_not_satisfy_coverage():
    data = package()
    source = copy.deepcopy(data['primary_reference']['images'][1])
    source['id'] = 'other-detail'
    data['additional_references'] = [{'asin': 'B0OTHER123', 'coverage_status': 'complete', 'images': [source]}]
    result = VALIDATOR.validate(data)
    assert any('additional_references[0]' in error and 'unmapped' in error for error in result['errors'])


def test_no_reference_assets_are_supported_but_failed_link_blocks_delivery():
    data = package()
    data['primary_reference'] = None
    for task in data['image_tasks']:
        task['content_mappings'] = []
        task['text_mappings'] = []
        for cell in task['scene_cells']:
            for key in ('source_image_id', 'source_scene', 'source_text'):
                cell.pop(key, None)
    assert VALIDATOR.validate(data)['ready_for_delivery']
    data['additional_references'] = [{'asin': 'B0FAILED12', 'coverage_status': 'failed', 'images': []}]
    assert not VALIDATOR.validate(data)['ready_for_delivery']
    data['additional_references'][0]['coverage_note'] = '补查后仍访问失败，主图/图册/A+ 均未读到'
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_visual_direction_duplicate_information_and_dimension_evidence():
    data = package()
    data['products'][0]['visual_direction'] = ''
    data['image_tasks'][3]['new_information'] = data['image_tasks'][1]['new_information']
    data['image_tasks'][2]['dimension_source']['kind'] = 'similar_competitor'
    data['image_tasks'][2]['supporting_visual']['dimension_relevance'] = ''
    errors = VALIDATOR.validate(data)['errors']
    for expected in ('visual_direction', 'repeats new_information', 'dimension_source', 'dimension_relevance'):
        assert any(expected in error for error in errors)


def test_multiple_products_are_not_limited_to_eight_total_tasks():
    data = package()
    variant = copy.deepcopy(data['products'][0])
    variant['id'] = 'V2'
    data['products'].append(variant)
    extra = copy.deepcopy(data['image_tasks'])
    for task in extra:
        task['id'] += '-V2'
        task['product_ids'] = ['V2']
        task['content_mappings'] = []
        task['text_mappings'] = []
        for cell in task['scene_cells']:
            for key in ('source_image_id', 'source_scene', 'source_text'):
                cell.pop(key, None)
    data['image_tasks'].extend(extra)
    assert len(data['image_tasks']) == 12
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_omitted_readable_images_need_observed_content():
    data = package()
    source = {'id': 'unused', 'role': 'gallery', 'omitted_reason': '品牌标志占满画面，没有产品或可借鉴布局'}
    data['primary_reference']['images'].append(source)
    assert not VALIDATOR.validate(data)['ready_for_delivery']
    source['content_elements'] = ['纯色背景正中仅有品牌标志']
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_duplicate_omission_must_point_to_adopted_source_across_links():
    data = package()
    source = {'id': 'unused', 'role': 'gallery', 'content_elements': ['白底产品排列，留白过大'],
              'omitted_reason': '与 source-main 的白底排列重复，保留图主体更大更清楚'}
    data['additional_references'] = [{'asin': 'B0OTHER123', 'coverage_status': 'complete', 'images': [source]}]
    assert not VALIDATOR.validate(data)['ready_for_delivery']
    for target in ['missing', 'unused']:
        source['duplicate_of'] = [target]
        assert not VALIDATOR.validate(data)['ready_for_delivery']
    source['duplicate_of'] = ['source-main']
    assert VALIDATOR.validate(data)['ready_for_delivery']
    other = {'id': 'also-unused', 'role': 'gallery', 'content_elements': ['模糊的品牌文字'],
             'omitted_reason': '品牌文字模糊，画面无产品'}
    data['primary_reference']['images'].append(other)
    source['duplicate_of'] = ['also-unused']
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_blanket_omissions_are_rejected_without_reference_quotas():
    data = package()
    for index, content in enumerate(['颈部佩戴近景', '链扣链节三分区特写']):
        data['primary_reference']['images'].append({
            'id': f'unused-{index}', 'role': 'aplus', 'content_elements': [content],
            'omitted_reason': 'A+品牌、其他字母或礼赠模块与当前A款的独立画面任务无新增价值。'})
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert any('blanket omitted_reason' in e for e in result['errors'])
    # Specific exclusions are valid; no minimum reference count is introduced.
    data['primary_reference']['images'][-2]['omitted_reason'] = '遮挡吊坠的高领衣物使佩戴位置不可见，不能用于比例判断'
    data['primary_reference']['images'][-1]['omitted_reason'] = '三个特写均为焊死挂环，本品为活动挂环，结构表达不适用'
    assert VALIDATOR.validate(data)['ready_for_delivery']


def test_failed_image_read_keeps_failure_instead_of_invented_content():
    data = package()
    for index in range(2):
        data['primary_reference']['images'].append({
            'id': f'failed-{index}', 'role': 'aplus', 'status': 'failed',
            'content_elements': [], 'omitted_reason': '原图 URL 返回 HTTP 404，无法读取'})
    data['primary_reference']['coverage_status'] = 'partial'
    data['primary_reference']['coverage_note'] = '两张 A+ 图片返回 HTTP 404，其余图册已读取'
    assert VALIDATOR.validate(data)['ready_for_delivery']


def integrated_package():
    data = package()
    data['schema_version'] = 3
    for task in data['image_tasks']:
        task['reference_gap_reason'] = '测试夹具只给主图嵌入参考，其余任务使用已映射内容。'
        task['composition'] = {
            'final_layout': '主画面在左侧占画布宽度约65%，右侧整合相关细节模块',
            'replacements': '使用当前变体产品，替换原参考中不适用文字',
            'optimizations': '模型将原居中构图重排为左右主辅，统一光线和文字层级',
        }
        task['instructions'] += '；' + '；'.join(task['composition'].values())
        for field in ('content_mappings', 'text_mappings'):
            for mapping in task[field]:
                mapping['placement'] = '最终右侧辅助区域'
                task['instructions'] += '；最终右侧辅助区域'
        task['own_content_mappings'] = []
        task['product_claim_sources'] = []
    main = data['image_tasks'][0]
    main['reference_images'] = ['/tmp/reference.jpg']
    main['visual_anchor'] = {'source_image_id': 'source-main', 'reference_slot': 1}
    main['instructions'] += '；参考图片1提供主体方向，按最终左右布局重新组合'
    return data


def test_single_uploaded_canvas_can_anchor_its_own_brief():
    data = integrated_package()
    data['primary_reference'] = None
    data['additional_references'] = []
    main = data['image_tasks'][0]
    data['image_tasks'] = [main]
    data['products'][0].update(image_count=1, image_count_instruction='换个背景，其他不变')
    main.update(content_mappings=[], text_mappings=[], reference_images=['internal/table-media/original.png'])
    own = {'id': 'product-v1', 'source': 'in/product.png', 'asset': 'original.png',
           'mapped_task_ids': [main['id']]}
    data['own_images'] = [own]
    main['visual_anchor'] = {'source_image_id': own['id'], 'reference_slot': 1}
    result = VALIDATOR.validate(data, require_plan=True)
    assert result['ready_for_delivery'], result['errors']
    for changes in ({'mapped_task_ids': []}, {'asset': 'another.png'}, {'source': ''}):
        data['own_images'] = [{**own, **changes}]
        assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_single_uploaded_size_edit_preserves_exact_requested_label():
    data = integrated_package()
    product = data['products'][0]
    quote = '把这张图片上的2.0/5cm改成1.5/3.8cm'
    product.update(image_count=1, image_count_instruction=quote)
    data.update(primary_reference=None, additional_references=[])
    size = data['image_tasks'][2]
    label = '1.5/3.8cm'
    size.update(content_mappings=[], text_mappings=[], reference_images=['internal/table-media/original.png'],
                dimension_labels=[label], on_image_text=f'Product Size {label}')
    size['instructions'] += f'；参考图片1为本次原图，{quote}'
    size['visual_anchor'] = {'source_image_id': 'product-v1', 'reference_slot': 1}
    own = {'id': 'product-v1', 'source': 'in/product.png', 'asset': 'original.png',
           'mapped_task_ids': [size['id']]}
    data['own_images'] = [own]
    data['image_tasks'] = [size]
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']

    for invalid_quote in ('做一张尺寸图', '把图片里的手机去掉', '把图上2.0/5cm改成1.5/4.8cm'):
        product['image_count_instruction'] = invalid_quote
        assert any('must pair' in error for error in VALIDATOR.validate(data)['errors'])
    product['image_count_instruction'] = '做一张尺寸图'
    assert any('no main_image' in error for error in VALIDATOR.validate(data)['errors'])
    product['image_count_instruction'] = quote
    own['source'] = 'out/candidate.png'
    assert any('no main_image' in error for error in VALIDATOR.validate(data)['errors'])
    own['source'] = 'in/product.png'
    del size['dimension_source']
    assert any('dimension_source' in error for error in VALIDATOR.validate(data)['errors'])



def test_v3_legacy_composition_remains_readable():
    result = VALIDATOR.validate(integrated_package())
    assert result['ready_for_delivery'], result['errors']


def test_visual_design_reaches_final_brief_including_typography_and_labels():
    data = integrated_package()
    task = data['image_tasks'][1]
    design = {
        'background': '沿用参考图片的厨房后景和前景台面层次',
        'palette': '保留参考的绿色标题底块与橙色强调标签',
        'typography': '沿用参考圆润无衬线半粗白字及标题比例',
        'labels': '保留参考圆角色牌和绿色细节窗描边',
    }
    task['composition']['visual_design'] = design
    task['instructions'] += '；' + '；'.join(design.values())
    assert VALIDATOR.validate(data)['ready_for_delivery']
    for field, value in design.items():
        missing = copy.deepcopy(data)
        missing['image_tasks'][1]['instructions'] = task['instructions'].replace(value, '')
        assert any(f'visual_design.{field}' in e for e in VALIDATOR.validate(missing)['errors'])
        missing = copy.deepcopy(data)
        del missing['image_tasks'][1]['composition']['visual_design'][field]
        assert any(f'visual_design.{field}' in e for e in VALIDATOR.validate(missing)['errors'])
    task['composition']['visual_design'] = []
    assert any('visual_design must be an object' in e for e in VALIDATOR.validate(data)['errors'])


def test_scene_can_have_no_title_while_grid_retains_four_titles():
    data = integrated_package()
    scene = data['image_tasks'][-2]
    scene['on_image_text'] = ''
    scene['composition']['visual_design'] = {
        'background': '沿用参考的室内使用场景',
        'palette': '沿用参考环境配色',
        'typography': '不新增文字，保留产品实际印刷',
        'labels': '不新增标题或标签',
    }
    scene['instructions'] += '；上图文字：无文字；' + '；'.join(scene['composition']['visual_design'].values())
    assert VALIDATOR.validate(data)['ready_for_delivery']
    assert len(data['image_tasks'][-1]['scene_cells']) == 4
    data['image_tasks'][-1]['scene_cells'][0]['output_text'] = ''
    assert any('requires a non-empty output_text title' in e for e in VALIDATOR.validate(data)['errors'])


def test_v3_keeps_design_notes_internal_without_losing_overlay_text():
    data = integrated_package()
    for task in data['image_tasks']:
        task['instructions'] = task['instructions'].replace(task['composition']['optimizations'], '')
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']
    task = next(task for task in data['image_tasks'] if task['text_mappings'])
    text = task['text_mappings'][0]['output_text']
    task['instructions'] = task['instructions'].replace(text, '')
    assert any('final instructions omit on-image text' in error
               for error in VALIDATOR.validate(data)['errors'])


def test_v3_rejects_missing_final_layout_and_unplaced_reference_module():
    data = integrated_package()
    data['image_tasks'][0]['composition']['final_layout'] = '未写入执行文字的新构图'
    del data['image_tasks'][0]['content_mappings'][0]['placement']
    errors = VALIDATOR.validate(data)['errors']
    assert any('composition.final_layout' in error for error in errors)
    assert any('content_mappings.placement' in error for error in errors)


def test_v3_rejects_unmapped_reference_and_unsourced_claim():
    data = integrated_package()
    data['image_tasks'][0]['visual_anchor']['source_image_id'] = 'source-detail'
    data['image_tasks'][0]['product_claim_sources'] = [{'claim': '未核对的材料'}]
    errors = VALIDATOR.validate(data)['errors']
    assert any('visual_anchor.source_image_id' in error for error in errors)
    assert any('actual product source_ref' in error for error in errors)


def test_v3_own_module_requires_source_and_final_placement():
    data = integrated_package()
    task = data['image_tasks'][1]
    task['own_content_mappings'] = [{'output_content': '本品连接结构', 'source_ref': '开发文档 D2', 'placement': '右下细节窗'}]
    task['instructions'] += '；本品连接结构放入右下细节窗'
    assert VALIDATOR.validate(data)['ready_for_delivery']
    del task['own_content_mappings'][0]['source_ref']
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_original_grid_scenes_require_individual_titles_even_without_source_text():
    for value in (None, '', '   ', 123):
        data = package()
        data['primary_reference'] = None
        for task in data['image_tasks']:
            task['content_mappings'] = []
            task['text_mappings'] = []
            for cell in task['scene_cells']:
                for key in ('source_image_id', 'source_scene', 'source_text'):
                    cell.pop(key, None)
        task = data['image_tasks'][-1]
        task['scene_cells'][0]['output_text'] = value
        result = VALIDATOR.validate(data)
        assert not result['ready_for_delivery']
        assert any('requires a non-empty output_text title' in e for e in result['errors'])


def test_grid_titles_must_reach_on_image_text_in_addition_to_instructions():
    data = package()
    data['image_tasks'][-1]['on_image_text'] = 'Use Scenarios'
    result = VALIDATOR.validate(data)
    assert not result['ready_for_delivery']
    assert sum('on_image_text omits four-grid title' in e for e in result['errors']) == 4


def test_v3_density_is_optional_and_legacy_density_need_not_reach_instructions():
    data = integrated_package()
    assert VALIDATOR.validate(data)['ready_for_delivery']
    for task in data['image_tasks']:
        task['composition']['density_plan'] = '旧包密度备注，不应强制写入交付文字'
    assert VALIDATOR.validate(data)['ready_for_delivery']
    del data['image_tasks'][0]['composition']['final_layout']
    assert not VALIDATOR.validate(data)['ready_for_delivery']


def test_size_can_omit_extra_panel_with_a_concrete_design_reason():
    data = package()
    size = data['image_tasks'][2]
    size['supporting_visual'] = {'kind': 'none', 'design_reason': '已在单只正面清楚标明两方向尺寸，独立场景不增加适配信息'}
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']
    for reason in ('', '   ', None):
        size['supporting_visual']['design_reason'] = reason
        assert not VALIDATOR.validate(data)['ready_for_delivery']


def multivariant_package():
    data = integrated_package()
    product = copy.deepcopy(data['products'][0])
    product.update(id='V2', product_content_image_id='product-v2', own_main_image_id='product-v2')
    data['products'].append(product)
    for task in data['image_tasks']:
        task['product_ids'] = ['V1', 'V2']
        task['output_count'] = 2
        task['output_groups'] = [
            {'id': task['id'] + '-' + pid, 'product_ids': [pid], 'replacements': '使用' + pid + '的产品图'}
            for pid in ['V1', 'V2']
        ]
        task['instructions'] += '；使用V1的产品图；使用V2的产品图'
    data['image_tasks'][0]['product_image_ids'].append('product-v2')
    return data


def test_multivariant_rows_preserve_two_outputs_per_layout():
    data = multivariant_package()
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']
    assert sum(t['output_count'] for t in data['image_tasks']) == 12


def test_multivariant_missing_output_route_and_wrong_count_fail():
    for mutation in ['missing', 'count', 'duplicate', 'unknown', 'id']:
        data = multivariant_package()
        task = data['image_tasks'][1]
        if mutation == 'missing':
            del task['output_groups']
        elif mutation == 'count':
            task['output_count'] = 1
        elif mutation == 'duplicate':
            task['output_groups'][1]['product_ids'] = ['V1']
        elif mutation == 'unknown':
            task['output_groups'][1]['product_ids'] = ['V3']
        else:
            task['output_groups'][1]['id'] = task['output_groups'][0]['id']
        assert not VALIDATOR.validate(data)['ready_for_delivery'], mutation


def test_shared_output_requires_evidence_and_counts_once():
    data = multivariant_package()
    task = data['image_tasks'][1]
    task['output_count'] = 1
    task['output_groups'] = [{'id': 'shared-detail', 'product_ids': ['V1', 'V2'], 'replacements': '展示共用的同款结构'}]
    task['instructions'] += '；展示共用的同款结构；V1与V2共用同一成品'
    assert not VALIDATOR.validate(data)['ready_for_delivery']
    task['output_groups'][0]['shared_reason'] = '两变体的开发资料确认图中可见的结构和文字完全一致'
    result = VALIDATOR.validate(data)
    assert result['ready_for_delivery'], result['errors']
    assert sum(t['output_count'] for t in data['image_tasks']) == 11


def test_explicit_final_scene_layouts_keep_default_four_grid_guard():
    data = package()
    final = data['image_tasks'][-1]
    final.update(type='scene', scene_mode='户外')
    for layout, quote in [('two_panel', '做一张由两张图拼凑成一张的室外场景图'),
                          ('three_panel', '画面主体为横向三格分图'),
                          ('single_scene', '找一张户外嘉年华游乐场场景')]:
        final['final_scene_instruction'] = {'layout': layout, 'quote': quote}
        assert not any('must end with a four_grid' in error
                       for error in VALIDATOR.validate(data)['errors'])
    final['final_scene_instruction']['quote'] = '优化末张'
    assert any('must end with a four_grid' in error
               for error in VALIDATOR.validate(data)['errors'])


def test_six_panels_require_one_requested_layout_and_six_distinct_cells():
    quote = '多场景图，' + '；'.join('第' + n + '个场景' + place for n, place in zip('一二三四五六', '甲乙丙丁戊己'))
    task = {'type': 'scene', 'final_scene_instruction': {'layout': 'six_panel', 'quote': quote},
            'source_brief': quote, 'scene_cells': [{'position': str(i), 'output_scene': str(i)} for i in range(6)]}
    assert VALIDATOR.explicit_final_scene(task)
    task['final_scene_instruction']['quote'] = task['source_brief'] = '提供六张参考照片'
    assert not VALIDATOR.explicit_final_scene(task)
    task['final_scene_instruction']['quote'] = task['source_brief'] = '按六格拼图排版'
    assert VALIDATOR.explicit_final_scene(task)
    task['scene_cells'][5]['output_scene'] = task['scene_cells'][0]['output_scene']
    assert not VALIDATOR.explicit_final_scene(task)


def test_two_photos_without_a_collage_instruction_do_not_authorize_two_panels():
    task = {'type': 'scene', 'final_scene_instruction': {'layout': 'two_panel', 'quote': '请提供两张图片作为参考'}}
    assert not VALIDATOR.explicit_final_scene(task)



def test_final_scene_can_follow_an_explicitly_selected_embedded_workbook_example():
    data = package()
    data['schema_version'] = 3
    final = data['image_tasks'][-1]
    quote = '参考例图，父母在圣诞节陪伴孩子，母亲和孩子戴上本款发箍'
    final.update(type='scene', scene_mode='single_scene', source_brief=quote,
                 final_scene_instruction={'layout': 'single_scene', 'quote': quote},
                 visual_anchor={'source_image_id': 'uploaded-scene', 'reference_slot': 1},
                 reference_images=['internal/table-media/example.jpg'])
    data['own_images'] = [{'id': 'uploaded-scene', 'source': 'in/作图要求.xlsx#Sheet1/例图7',
                           'asset': 'example.jpg', 'mapped_task_ids': [final['id']]}]

    def layout_errors(value):
        return [e for e in VALIDATOR.validate(value)['errors']
                if 'must end with a four_grid' in e or 'requires an explicit final scene layout' in e]

    assert not layout_errors(data)
    for field, value in (('source', 'https://example.com/example.jpg'),
                         ('asset', 'different.jpg'), ('mapped_task_ids', ['T1'])):
        invalid = copy.deepcopy(data)
        invalid['own_images'][0][field] = value
        assert layout_errors(invalid), field
    invalid = copy.deepcopy(data)
    invalid['image_tasks'][-1]['source_brief'] = '没有要求按这张例图排版'
    assert layout_errors(invalid)
    conflicting = quote + '，版式要四宫格'
    final.update(source_brief=conflicting, final_scene_instruction={'layout': 'single_scene', 'quote': conflicting})
    assert layout_errors(data)

def focused_package():
    data = integrated_package()
    data['schema_version'] = 4
    for task in data['image_tasks']:
        answer = task['new_information']
        task['buyer_question'] = '买家如何辨认' + answer
        task['instructions'] += '；' + answer + '；本款滤芯呈扁圆形'
        task['product_checks'] = [{'product_id': 'V1', 'source_ref': 'product-v1', 'expected': '本款滤芯呈扁圆形'}]
        if task['type'] == 'size':
            task['dimension_arrows'] = []
            for label, edge, position in zip(task['dimension_labels'], ['左端至右端', '前沿至后沿', '底面至顶面'],
                                             ['底部横线', '右侧纵线', '侧面标线']):
                task['dimension_arrows'].append({'label': label, 'endpoints': edge, 'placement': position})
                task['instructions'] += f'；{position}，{edge}，标{label}'
    return data


def test_v4_focus_links_questions_evidence_and_concrete_checks_to_the_visible_row():
    data = focused_package()
    assert VALIDATOR.validate(data)['errors'] == []
    first, second = data['image_tasks'][:2]
    second['buyer_question'] = first['buyer_question'] + '？'
    second['product_checks'][0]['source_ref'] = 'another-variant-photo'
    second['instructions'] += '；参考图片1见 dacafa_微信图片_391_27.jpg'
    errors = VALIDATOR.validate(data)['errors']
    for detail in ('distinct buyer_question', 'current variant evidence', 'instead of filenames'):
        assert any(detail in error for error in errors)


def test_v4_detects_rephrased_rows_with_the_same_source_content_and_accepts_visible_difference():
    data = focused_package()
    earlier, later = data['image_tasks'][1], data['image_tasks'][3]
    later['content_mappings'] = copy.deepcopy(earlier['content_mappings'])
    result = VALIDATOR.validate(data)['errors']
    assert any('same visual modules' in msg for msg in result)
    later['distinct_from'] = {earlier['id']: '剖面露出过滤层与外框的接合边缘'}
    assert any('same visual modules' in msg for msg in VALIDATOR.validate(data)['errors'])
    later['instructions'] += '；剖面露出过滤层与外框的接合边缘'
    assert not any('same visual modules' in msg for msg in VALIDATOR.validate(data)['errors'])


def test_v4_dimensions_keep_correct_value_endpoints_and_placement_together():
    data = focused_package()
    size = next(t for t in data['image_tasks'] if t['type'] == 'size')
    arrows = size['dimension_arrows']
    arrows[0]['placement'], arrows[1]['placement'] = arrows[1]['placement'], arrows[0]['placement']
    assert any('dimension_arrows' in msg for msg in VALIDATOR.validate(data)['errors'])


def test_v4_literal_filename_on_image_is_allowed_and_historical_brief_is_readable():
    data = focused_package()
    task = data['image_tasks'][1]
    task['on_image_text'] += '\nDesign.png'
    task['instructions'] += '；标题另含 Design.png'
    assert not any('instead of filenames' in msg for msg in VALIDATOR.validate(data)['errors'])
    assert VALIDATOR.validate(integrated_package())['errors'] == []


def test_new_gallery_plan_gate_preserves_historical_and_uploaded_edit_checks():
    data = focused_package()
    assert VALIDATOR.validate(data)['ready_for_delivery']
    assert VALIDATOR.validate(data, edit_sheet=True, require_plan=True)['ready_for_delivery']
    errors = VALIDATOR.validate(data, require_plan=True)['errors']
    assert len(errors) == 1 and 'V1].gallery_plan' in errors[0]
    plan = data['products'][0]['gallery_plan'] = {
        'category': '滤芯', 'reference_priorities': '保留放置过程和实际使用位置',
        'wearable': False, 'use_views': {'T-M1': '分步展示放置产品的动作'},
        'size': 'show', 'size_reason': '核对三个方向的实测尺寸，便于选购',
    }
    # T3 is a size image. Its presence matters, its position is flexible.
    assert VALIDATOR.validate(data, require_plan=True)['errors'] == []
    plan['size'] = 'omit'
    assert any('conflicts' in e for e in VALIDATOR.validate(data)['errors'])
    plan.update(size='pending', size_reason='外框测量端点待核对')
    assert any('外框测量端点待核对' in e for e in VALIDATOR.validate(data)['errors'])
    plan['size'] = 'show'
    plan['reference_priorities'] = ' '
    assert any('reference_priorities' in e for e in VALIDATOR.validate(data)['errors'])


def plan_errors(plan, rows):
    errors = []
    tasks = [dict(id=id_, type=kind, instructions=text) for id_, kind, text in rows]
    VALIDATOR.validate_gallery_plan({'id': '本款', 'gallery_plan': plan}, tasks, errors)
    return errors


def test_earring_views_have_to_reach_two_real_rows_of_the_current_variant():
    plan = {
        'category': '耳环', 'reference_priorities': '合并重复花纹，展示垂落位置和穿搭',
        'size': 'show', 'size_reason': '吊坠不含耳钩', 'wearable': True,
        'use_views': {'T3': '耳侧展示垂落位置', 'T6': '半身展示礼服搭配'},
    }
    rows = [('T2', 'size', '吊坠长宽'), ('T3', 'closeup_scene', '真人耳侧展示垂落位置'),
            ('T6', 'scene', '半身展示礼服搭配')]
    assert not plan_errors(plan, rows)
    assert any('conflicts' in e for e in plan_errors(plan, rows[1:]))
    assert any('use_views[T6]' in e for e in plan_errors(plan, rows[:2]))
    plan['use_views']['T6'] = '耳侧展示垂落位置'
    duplicate = rows[:2] + [('T6', 'scene', '同样用耳侧展示垂落位置')]
    assert any('repeats' in e for e in plan_errors(plan, duplicate))
    plan['use_views'].pop('T6')
    assert any('2 distinct' in e for e in plan_errors(plan, rows))
    plan['use_exception'] = '用户指定只做一张佩戴近景，其余用静物'
    assert not plan_errors(plan, rows)


def test_winter_set_can_show_known_measurements_and_keep_two_wearing_goals():
    plan = {
        'category': '帽袜手套', 'wearable': True, 'reference_priorities': '整套与手部动作分别呈现',
        'size': 'show', 'size_reason': '帽高已确认，省略可选且未核实的毛球直径',
        'use_views': {'A': '冬季户外穿戴整套', 'B': '手握杯子展现腕口'},
    }
    rows = [('A', 'main_image', '冬季户外穿戴整套'), ('B', 'scene', '手握杯子展现腕口'),
            ('C', 'size', '帽高')]
    assert not plan_errors(plan, rows)
    plan.update(use_views={}, use_exception='上传人明确要求三件全部平铺')
    assert not plan_errors(plan, [('C', 'size', '帽高'), ('D', 'detail', '三件平铺')])


def test_sticker_use_without_unnecessary_size_or_wearing_requirement():
    plan = {
        'category': '贴纸', 'reference_priorities': '保留本款印花和揭贴步骤',
        'size': 'omit', 'size_reason': '用户明确只展示原图案与揭贴步骤',
        'wearable': False, 'use_views': {'B': '揭起原图案贴纸贴在卡片上'},
    }
    rows = [('A', 'main_image', '本款印花'), ('B', 'process', '揭起原图案贴纸贴在卡片上')]
    assert not plan_errors(plan, rows)
    plan['use_views'] = {}
    assert any('1 distinct' in e for e in plan_errors(plan, rows))
    plan.update(wearable='false', use_views=[])
    assert any('boolean' in e for e in plan_errors(plan, rows))
