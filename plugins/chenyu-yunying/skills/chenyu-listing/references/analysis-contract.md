# 分析脚本接口

`listing-package.json` 是生成、校验和交付之间的内部接口。买家可见内容不得包含内部审核字段。

## 五点正文复核

五点严格五条，每点回答一个购买问题。默认用目标站点语言写 2–4 句，正文超过 200 个字符，不计 Emoji 和小标题。先写具体特点，再从各参考链接的原始卖点中选取适用于本款的细节，说明材质表现、固定方式、套装组成、操作条件、适配范围或代表性使用场景。每句都要增加有依据的信息。只有一句或正文不超过 200 个字符时，逐点回查参考原文和本变体已确认的事实。补查后资料仍不足可保留短写，在 `short_bullet_reviews` 逐点记录依据，禁止重复或编造细节凑字数。 从全部用户参考的每个原始卖点反查本款的成稿。一个点含多个重要属性时拆开核对；记录每项采用位置或与本款明确冲突、仍待核实、与其他点重复等具体依据。裁切尺寸差异只校正尺寸及受影响的边缘，其他工艺单独判断。适配、认证和质保继续遵守原有约束。

每个 listing 仅为需要短写的点填写下列复核记录，键名按实际点位取 `bullet_1` 至 `bullet_5`。某一点缺少资料时，其他点仍按默认要求展开。复核通过即可交付，无需请用户逐点确认。

```json
"short_bullet_reviews": {
  "bullet_3": {
    "reason": "limited_evidence",
    "checked_evidence": ["B0ABCDE123 第2点", "F1"],
    "detail": "已写入表面处理，复核后仍缺适用湿度和清洁方式"
  }
}
```

`limited_evidence` 仅用于补查后确无可写细节的点。`checked_evidence` 必须列出该点实际复核的材料，每项填写有原文的 `ASIN 第N点` 或当前变体的已确认事实编号。`detail` 逐点写明仍缺的具体信息。临时读取失败先按取材流程补取。另有明确要求时使用 `market_limit`（写明已核实的站点或类目字数上限）、`requested_concise`（记录用户明确提出的简写要求）或 `preserved_copy`（记录局部修改时明确要求保留的字段）。这些记录保存在内部业务包。命令行交付校验会为缺失或无效复核的短点指出站点、变体和点位。直接调用 Python 函数校验当前交付包时默认执行相同检查。历史诊断可用 `require_bullet_depth_review=False` 只提示需要补查的短点。

## 最小结构

```json
{
  "source_mapping_version": 2,
  "search_term_policy_version": 5,
  "targets": ["DE"],
  "variants": [{"id": "V1", "marketplaces": ["DE"]}],
  "facts": [
    {
      "id": "F1",
      "source_type": "own_product",
      "status": "confirmed",
      "field": "material",
      "value": "Polyester",
      "variant_ids": ["V1"],
      "source": {"sheet": "Product", "cell": "B2"}
    },
    {
      "id": "F2",
      "source_type": "same_product_evidence",
      "same_product_confirmed": true,
      "status": "confirmed",
      "field": "installation",
      "value": "Mittige Öffnung und Seitenschlitz",
      "variant_ids": ["V1"],
      "source": {"asin": "B012345678", "field": "bullet_3", "user_message": "同款确认"}
    }
  ],
  "competitors": [
    {
      "id": "C1",
      "marketplace": "DE",
      "product_group": "P1",
      "status": "complete",
      "asin": "B012345678",
      "url": "https://www.amazon.de/dp/B012345678",
      "title": "...",
      "bullets": ["竞品第1点原文", "竞品第2点原文", "竞品第3点原文", "竞品第4点原文", "竞品第5点原文"],
      "description": "..."
    }
  ],
  "keywords": [
    {"marketplace": "DE", "phrase": "Weihnachtsbaumdecke", "aliases": ["Baumdecke"], "is_core": true},
    {"marketplace": "DE", "phrase": "Weihnachtsbaum Rock", "aliases": [], "is_core": true},
    {"marketplace": "DE", "phrase": "Tannenbaumdecke", "aliases": [], "is_core": true},
    {"marketplace": "DE", "phrase": "Baumschmuck Unterlage", "aliases": [], "decision": "adopt"}
  ],
  "mappings": [
    {
      "marketplace": "DE",
      "variant_id": "V1",
      "fact_ids": ["F1", "F2"],
      "buying_reasons": ["Abdeckung", "einfache Platzierung"],
      "keywords": ["Weihnachtsbaumdecke", "Weihnachtsbaum Rock", "Tannenbaumdecke", "Baumschmuck Unterlage"],
      "listing_fields": ["title", "item_highlights", "bullet_1", "bullet_2", "bullet_3", "bullet_4", "bullet_5", "description", "search_terms"]
    }
  ],
  "search_term_audits": [
    {
      "marketplace": "DE",
      "variant_id": "V1",
      "phrase": "christbaum teppich",
      "retained_tokens": ["teppich"],
      "intent_reason": "当地买家寻找树底铺垫的别称，christbaum 已由前台覆盖。",
      "source_phrase": "christbaum teppich",
      "source_language": "de",
      "target_language": "de",
      "search_marketplace": "DE",
      "search_query": "christbaum teppich",
      "search_evidence": "internal/de-christbaum-teppich-results.json",
      "source_asin": "B012345678",
      "source_tool": "sellersprite_reverse_asin",
      "source_marketplace": "DE",
      "organic_results_checked": 20,
      "relevant_results": 16,
      "relevance_band": "high",
      "specificity": "product_specific",
      "product_match_reason": "完整短语指向铺在圣诞树底部的装饰垫，结构与用途匹配",
      "decision": "adopt",
      "local_volume_claimed": false
    },
    {
      "marketplace": "DE",
      "variant_id": "V1",
      "phrase": "christbaum unterlage",
      "retained_tokens": ["unterlage"],
      "intent_reason": "与树底铺垫的结构和用途匹配，保留当地别称。",
      "source_phrase": "christbaum unterlage",
      "source_language": "de",
      "target_language": "de",
      "search_marketplace": "DE",
      "search_query": "christbaum unterlage",
      "search_evidence": "internal/de-christbaum-unterlage-results.json",
      "source_asin": "B012345678",
      "source_tool": "reference_title_terms",
      "source_field": "title",
      "source_marketplace": "DE",
      "organic_results_checked": 20,
      "relevant_results": 15,
      "relevance_band": "high",
      "specificity": "product_specific",
      "product_match_reason": "完整短语指向铺在圣诞树底部的装饰垫，结构与用途匹配",
      "decision": "adopt",
      "local_volume_claimed": false
    }
  ],
  "listings": [
    {
      "marketplace": "DE",
      "language": "de-DE",
      "variant_id": "V1",
      "title": "...",
      "title_keywords": ["Weihnachtsbaumdecke"],
      "title_size_term": "",
      "title_size_reason": "",
      "critical_differentiators": ["5-lagig"],
      "title_scene": "",
      "title_quantity": 1,
      "title_quantity_term": "",
      "color_mode": "single",
      "title_color_terms": [],
      "compatibility_required": false,
      "primary_compatibility_term": "",
      "compatibility_terms": [],
      "title_reference": "Weihnachtsbaumdecke ← B012345678 标题（原文短语）；5-lagig ← 自有事实 F1",
      "title_phrase_sources": [
        {"phrase": "Weihnachtsbaumdecke", "asin": "B012345678", "source_field": "title", "source_phrase": "竞品标题原文短语"},
        {"phrase": "5-lagig", "fact_id": "F1"}
      ],
      "item_highlights": "...",
      "item_highlights_reference": "重要词组 ← B012345678 第2点（原文短语）；自有规格 ← 自有事实 F1",
      "item_highlights_phrase_sources": [
        {"phrase": "重要词组", "asin": "B012345678", "source_field": "bullet_2", "source_phrase": "竞品第2点原文短语"},
        {"phrase": "自有规格", "fact_id": "F1"}
      ],
      "bullets": ["...", "...", "...", "...", "..."],
      "bullet_references": ["B012345678 第1点（采用的主题）", "B012345678 第2点（采用的主题）", "B012345678 第3点（采用的主题）", "B012345678 第4点（采用的主题）", "B012345678 第5点（采用的主题）"],
      "description": "<p>...</p>",
      "description_reference": "参考开发表及 B012345678 第1-5点",
      "front_end_attributes": ["Rot", "120 cm"],
      "buyer_visible_variant_terms": [],
      "primary_reference_asin": "B012345678",
      "search_terms": "christbaum teppich unterlage",
      "search_terms_reference": "参考 B012345678 卖家精灵反查、参考标题及 Amazon DE 前20个自然结果",
      "claim_fact_ids": ["F1", "F2"],
      "field_fact_ids": {
        "title": ["F1"],
        "item_highlights": ["F1", "F2"],
        "bullet_1": ["F1"],
        "bullet_2": ["F2"],
        "bullet_3": ["F1"],
        "bullet_4": ["F2"],
        "bullet_5": ["F1"],
        "description": ["F1", "F2"]
      },
      "notice_fact_ids": [],
      "translations": {
        "title": "...",
        "item_highlights": "...",
        "bullets": ["...", "...", "...", "...", "..."],
        "description": "<p>...</p>",
        "search_terms": "..."
      }
    }
  ],
  "limits": {
    "DE": {"title_chars": 75, "item_highlights_chars": 125, "search_terms_bytes": 249}
  }
}
```

## 字段规则

### facts

- `source_type=own_product`：来自开发资料、自有图片或用户明确说明。本工作流按用户已授权的“默认参考第一条链接，仅改本品明确的实质差异”执行时，适用于当前变体且不与已有事实冲突的细节可作为本次写作采用的产品属性，仍保留 `status=confirmed`，但须在内部 `source` 记录首链接 ASIN、原文点位和用户授权；此状态表示本次可用于草稿，不表示已独立测量实物。交付“产品内容”只显示属性值，供后续人工微调。
- `source_type=same_product_evidence`：必须同时满足 `same_product_confirmed=true`、`status=confirmed`，并在 `source` 中保存有效 ASIN 和同款确认来源。
- `source_type=material_match_evidence`：自有材料与竞品材料一致且其功能适用于本品时，可记录竞品 ASIN/五点位置及自有材料来源，并将该功能作为已确认事实用于 Listing；不要求把竞品整体确认为同款。材料匹配说明保留在内部事实记录，不写给买家。
- 同款或同材料功能依据不得用于迁移品牌、冲突规格/数量/配件、认证、质保、售后或竞品独有版本。

### listings

Item Name 的每个实义短语标注竞品标题或当前参考 ASIN 的真实反查原词；同站点、同变体反查审核须支持该当地表达。Highlights 映射到标题或原始卖点；五点仍只取原始卖点，自有资料仅校正实质差异。 开发表的明确差异记录原文、单元格、实质差异及改动位置。

`field_fact_ids` 是本字段实际属性的核对记录，不是扩写授权，不得所有字段套用全量事实编号。`title_phrase_sources`、`clause_sources` 的具体原文必须支持对应修饰词、工艺、作用及结果；同一部位的词语不等于支持整句。作图方案或 AI 效果图不能标为已确认本品事实，即使曾被复制进产品内容页也须追溯上游来源。

- 标题优先取自全部有效参考标题，当前匹配参考 ASIN 的真实反查短语可补充买家叫法。选 1–3 个独立搜索意图；同一名称与其加长版合并，排除宽泛场合、孤立形容词和其他商品。保留来源站点，未核实当地数据时不声称当地搜索量。 所有 title_keywords 仍须在同站关键词中标为核心，并由原词或 alias 自然进入标题。
- `title_size_term`、`title_size_reason` 默认空。竞品标题中出现尺寸即可采用并填写，不额外判断其是否为主要卖点；标题最多一组尺寸，必须与 `title_size_term` 一致并置于末尾，`title_size_reason` 记录参考 ASIN、标题原文及必要的本品差异修正。
- `critical_differentiators` 只列能影响购买、适配或价格的重要差异；每项必须出现在标题前部。
- `title_scene` 可空；非空时必须出现在标题。
- `title_quantity` 为正整数。等于 1 时 `title_quantity_term` 为空；大于 1 时数量短语必须紧贴第一核心产品词。若 Item Highlights 又用同一整包数量修饰同一产品名称，校验器报错；不同含义的数量必须明确所数对象并人工复核。
- `item_highlights` 与 `item_highlights_reference` 必填。
- `front_end_attributes` 收录未直接写在文案对象中的已填前台属性，Search Terms 去重时一并计算。
- `buyer_visible_variant_terms` 默认空数组。只有用户明确确认属于买家公开名称的变体词才可加入；没有进入此清单的 `Design A/B/C` 等内部编号不得出现在买家可见字段。
- `primary_reference_asin` 指向用户第一条参考，作为缺失产品属性的默认依据，不限制五点取材或顺序；五点充分整合全部有效链接，优先覆盖相关实质内容并合并同义信息。本品描述明确且有实质差异时才局部替换。五条 `bullet_references` 逐短句映射实际原文来源，且各自至少引用一个已在 `competitors[].bullets` 读取的 `ASIN 第N点（采用的主题）`；一条可列多个来源，但每个点位分别写完整 ASIN 和编号，自有事实可作为附加依据。新包的完整短句结构见下节。校验器检查点位存在，实际写作须按 [五点取材与去重](bullet-evidence.md) 复核主题、展开细节与原文的语义对应及五条的信息差异；标题、图册和开发文档不能替代原始竞品五点。与 `field_fact_ids.bullet_1` 至 `bullet_5` 对应核对本品事实；详情另用 `description_reference` 和 `field_fact_ids.description` 记录。五条不要求与首链接固定映射。允许一个来源中的不同事实分配到不同条，但同一事实换说法不算独立主题；内部 `bullet_outline` 保留主题、采用点位、信息增量和合并/排除理由，不增加交付工作表。
- Item Name 的每个实义短语标注竞品标题或当前参考 ASIN 的真实反查原词；同站点、同变体反查审核须支持该当地表达。Highlights 映射到标题或原始卖点；五点仍只取原始卖点，自有资料仅校正实质差异。 反查词的 title_phrase_sources 记录 phrase、asin、source_marketplace、source_field=reverse_asin、source_phrase，参考列格式为“当地词组 ← ASIN 反查词（原词）”。
- `field_fact_ids` 必须为 `title`、`item_highlights`、`bullet_1` 至 `bullet_5` 和 `description` 分别提供至少一个已确认事实编号；这些编号必须同时存在于 `claim_fact_ids`，且适用于当前变体。字段新增任何具体宣称时先更新事实映射，再写文案。
- 适配型产品设置 `compatibility_required=true`。`primary_compatibility_term` 保存必须进入 Item Name 和五点 1 的主要系列/型号/替换件号；`compatibility_terms` 保存必须由 Item Name＋Item Highlights 完整覆盖、并在 HTML 详情完整列出的已确认兼容标识。中文标题＋Item Highlights、五点 1 和详情也必须保留相同标识。非适配型产品保留 `false` 和空值。
- `translations` 必填，逐字段保存完整中文翻译。它只翻译目标语言买家文案，不得混入事实状态、资料来源、包装核算、竞品差异或审核过程；五点必须正好五条。`translations.description` 必须是与 `description` 标签序列及编号顺序对应的中文 HTML，只翻译可见文字，保留 `<p>`、`<b>`、`<br>` 原始标签。生成 Excel 前，目标语言和此对象必须一起通过校验。
- Item Name、Item Highlights、五点和详情可以重复核心词、关键事实、尺寸和场景，不设跨字段机械去重错误。

### 逐短句来源（新包必填）

新生成包顶层设置 `source_mapping_version: 2`。旧包可读取，但修改或重新交付时升级；旧版校验通过不代表已满足逐短句溯源。

每个 listing 新增 `clause_sources` 对象，键为 `bullet_1` 至 `bullet_5`、`description`，值为短句数组。条目格式：

```json
{"text": "目标文案中的一个最小有意义短句", "sources": [
  {"asin": "B012345678", "source_field": "bullet_2", "source_phrase": "实际读取的原文短句"}
]}
```

- `sources` 记录实际内容来源，`field_fact_ids` 单独记录本品适用性核对。同一参考描述被本品事实核实后，sources 仍保留参考 ASIN，不必追加 fact_id；事实编号只用于它实际补充或校正的短语。若参考写45cm而本品为40cm，通用产品卖点仍映射参考，40cm独立映射本品事实，不能把整句尺寸称为参考原文支持。
- 每个独立属性、用途或结果分别映射；同句中的几个分句来自不同位置时拆开。一个不可再拆的表达确实由多个来源共同支持时，sources 可有多项；不要整条五点或整篇详情挂一组混合来源。
- 五点的来源允许参考原文真实存在的 bullet_N，包括第六点及之后；详情还可用普通或 A+ 描述。
- 原文 source_phrase 必须真实存在于所指字段；目标 text 必须存在于去 HTML 标签后的目标文案。本品事实必须适用当前变体，且列于该字段 field_fact_ids。
- 每条 `bullet_references` 与 `description_reference` 逐项写 `目标短句 ← ASIN 第N点（原文短句）`、`目标短句 ← ASIN 详情（原文短句）` 或 `目标短句 ← 自有事实 F1`；融合来源分别列映射。保留现有 Excel 参考列，可换行，不新建审核表。每条五点至少有一个短句实际绑定竞品原始五点；有竞品研究时，详情也必须采用真实五点、详情或A+内容，不能整篇仅映射自有事实。这只是结构最低检查，实际核心内容仍须以适用参考为主，不能靠引用一句或在参考列额外挂点位充数。
- 去 HTML 后正文、小标题里的具体卖点及参数都须覆盖。纯栏目标题（如“产品参数”）或语法连接词可写 `{"text":"...", "kind":"editorial", "reason":"栏目标题/语法连接"}`；不能用此类型豁免产品属性、修饰词或用途。标题与 Highlights 继续用已有逐词组映射；冠词/介词可随所属词组一起映射，无须为其寻找独立来源。若有连接词未被词组覆盖，在 `editorial_phrases.title` 或 `editorial_phrases.item_highlights` 数组记 `{"text":"und", "reason":"语法连接词"}`，用于完整覆盖检查。
- 校验器检查短句覆盖、字段点位、原文存在、事实绑定及可见参考对应；语义是否支持、翻译是否准确、短句是否足够细和 editorial 是否滥用须实际复核。不能声称这些语义问题已被脚本证明。

### search_term_audits

v4 新增概念台账 `search_term_concepts`、完整查询清单 `search_query_inventory`、审核关联 `concept_id`，重做须带 `previous_search_terms` 及必要的逐词排除记录。具体长尾可用 `source_product_match` 依据，不以精确款式在20条结果中的占比作为唯一入选条件。完整字段见跨语言复核末节。

Search Terms 上限 249 UTF-8 字节，无最低目标。先审完整短语的成品购买意图，再审前台去重后实际保留的词，删除偏向原材料、其他商品、宽泛品类或失去含义的词。允许把来源充分的准确短字段交付；前台已覆盖全部精准候选时允许留空。

- 每个含竞品证据的站点/变体保存卖家精灵反查、全部有效参考链接标题词以及 Amazon 搜索相关性记录；前台去重后有效词不足时，继续加入其他同类商品标题词。
- 卖家精灵候选使用 `source_tool=sellersprite_reverse_asin`；必须包含 `primary_reference_asin` 的反查，补查其他相关 ASIN 时可增加记录，所有反查 `source_asin` 均须存在于 `competitors`。
- 参考标题候选使用 `source_tool=reference_title_terms`、`source_field=title`，其 `source_asin` 必须存在于 `competitors`；可以来自任一有效参考链接，不限第一条。
- 额外同类商品标题候选使用 `source_tool=same_category_title_terms`、`source_field=title`；对应 ASIN 与标题须加入 `competitors`，并先排除不同产品结构、用途、规格和配件词。此来源补充前两类，不替代全部有效参考链接的检查。
- 有搜索则 `organic_results_checked` 如实记录（可少于 20）；无搜索用 source_product_match，计数留 null，等级 not_measured。以下比例只作集中度记录，不作选词门槛：`relevant_results / organic_results_checked` 不低于 70% 为 `high`，40%–69% 为 `medium`，低于 40% 为 `low`。
- 当前新写和重做使用 `search_term_policy_version=5` 与 `source_mapping_version=2`。完整接口见 `analysis-contract.md`；旧业务包可按原版本只读复核。
- 已采用候选记录 retained_tokens（本候选前台去重后审核通过的实际小写词元）及 intent_reason（买家要找的成品、剩余词如何增加准确覆盖）。在前台完整覆盖时可为空数组。所有采用项的 retained_tokens 并集必须等于实际后台词集合；无可用剩余词的候选可整体排除。

## 脚本

```powershell
python scripts/validate_listing_package.py listing-package.json --out package-review.json
python scripts/analyze_listing.py listing-package.json --out listing-analysis.json
```

`validate_listing_package.py` 检查站点/变体覆盖、事实与同款证据、逐字段事实绑定、75/125 字符限制、1–3 个独立核心搜索短语及标题尺寸末尾规则、数量与关键差异位置、适配型产品在标题/Highlights/五点 1/详情及中文翻译中的兼容标识覆盖、五点来源记录与逐字段已确认事实映射、内部变体编号泄漏、五点数量/格式/正文长度、HTML 详情结构、Search Terms 增量词、卖家精灵与参考标题来源审计（含额外同类标题），以及已采用增量词是否全部写入。它同时拒绝目标语言和中文翻译中的证据状态、资料来源、参考产品、竞品差异和其他内部审核叙述。`ready_for_delivery=false` 时不得将文案标为已完成审核。

`analyze_listing.py` 输出竞品独立商品组频次、字段覆盖、Item Name/Item Highlights/五点/Search Terms 长度，以及与竞品连续 8 词重合的人工复核提示。重合提示不等于抄袭判定，也不会禁止同款事实在多个前台字段自然重复。

## 关键词覆盖报告（派生结果）

候选沿用 `search_term_concepts` / `search_term_audits`；原词来源、产品适用理由和排除记录不变。`review_keyword_coverage.py` 从最终字段重新计算内部 JSON/CSV，`validate_listing_package.py` 返回的 `keyword_coverage` 同步包含逐站/变体结果，无需人工回填覆盖字段。每行包含 `characters`、`utf8_bytes`、`candidate_count`、`incremental_pool_bytes`、候选 `exact_front_end_fields` / `front_end_tokens_by_field` / `backend_tokens` / `uncovered_tokens` 和 `previous_terms` 去向。`next_actions` 指向补本地化、核对落位、补查或复核历史词；`target_reached` 仅表示容量目标，不表示语义质量通过。缺少目标站点/变体的文案会单列 `create_missing_listing`。详见 [执行顺序与内部覆盖表](search-localization.md)。

每个 listing 的 reference_point_review 按用户参考的原始卖点逐项记录 {asin, point, source_phrase, field}；field 为 bullet_1 至 bullet_5 或 description，原文须与该处 clause_sources 的证据对应。一个卖点内多个重要属性分行记录。未采用项改填 decision（conflict / unverified / duplicate / not_relevant）和具体 reason。内部校验覆盖每个原始点，逐项语义与适用性仍须核对。

逐句核对每个原始卖点的实质信息。若一句含多个关键属性，分别记录落实位置或各自的排除原因；未采用的独立句也须复核。
