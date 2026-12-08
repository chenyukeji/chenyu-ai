# 跨语言搜索词与短字段复核

生成或补充 Search Terms 时执行。目标是把实际来源中的产品概念转成当地买家会搜索的叫法，增加高相关覆盖；AI 翻译本身不证明当地搜索量或相关性。

## 词池先于前台写作，交付前逐站闭环

首次生成和微调都按“产品概念 → 各站完整候选 → 前台分配 → 后台去重装填 → 缺口补查 → 逐站复核”执行。后台词长度只是容量指标，不是相关性得分；不能以德国站词池充分代替法国、意大利、西班牙站的研究，也不要求四站字数或词数相同。

1. **写作前建立词池。** 从实际参考标题、真实反查词及本品事实核对中提取适用的产品名称、当地别称、结构、主题、真实用途；本品事实用于确认适用性，不凭空创造搜索来源。保存 `search_term_concepts` 和各目标站点/变体的完整短语审核 `search_term_audits`。原始词池保留完整短语及排除项，不因后来进入前台就删除候选记录。各语言独立组织自然商品叫法，不先写德国版再逐词翻译；同一概念可有多个自然表达，不为凑候选条数排列词序或批量添加形容词。
2. **先审核短语，再拆词。** 逐条判断“买家搜索这个短语，是否在找当前产品”，保留来源和具体适用理由。优先产品名称、真实别称和能区分商品的具体长尾；“漂亮、优质”等无依据夸赞不作为补字素材；排除购买意图过宽的品类、用途、场景和季节词。准确的材质、结构或主题修饰可以保留在完整产品短语中，不把所有形容词一律禁用；品牌、错误用途和其他产品类型排除。
3. **前台按阅读需要分配。** 核心词自然进入标题和正文，适用别称进入有意义的句子，仍遵守各字段既有取材规则。不把词池全塞入正文，也不为了后台长度删掉前台必要信息。后台承接尚未覆盖的有效词元，完整短语始终留在审核表；后台拆词后的外观不能代替完整短语相关性判断。
4. **用当前成品重算覆盖。** 前台定稿后装填 Search Terms，运行下方覆盖工具，分别检查每个站点/变体的完整短语、前台位置、后台词和遗漏词。`exact_front_end_fields` 是完整词组实际出现的位置；`front_end_tokens_by_field` 只表示词元出现，不代表短语自然、不代表 Amazon 已索引。`target_reached=true` 也不代表质量通过。
5. **按购买意图补查。** 对真正缺失的名称、功能、型号或别称补查当地同类商品；前台已覆盖的词据实记录。
6. **每次修改重新检查。** 改标题、五点、详情或关键词后都重算覆盖。基于选定基底填写 `previous_search_terms`；有旧包时可用工具 `--previous` 对比，没有旧包则从原 Excel 相应站点/变体读出，不用空串冒充基底。检查原词是进入前台、仍在后台，还是有依据地被删除；不得仅因后台字节减少判定退步，也不得把无理由丢词视为完成。变体 ID 变更须核对真实对应关系，不猜测配对。

### 内部覆盖表

使用既有包字段直接计算，不手填一份可能过时的覆盖结果。写作中可以对草稿运行，最终交付前必须用最终包再运行：

```sh
python scripts/review_keyword_coverage.py internal/listing-package.json --out internal/keyword-coverage.json --csv internal/keyword-coverage.csv
```

已有选定版本的包时加 `--previous internal/previous-listing-package.json`。JSON 按站点/变体输出字符数、UTF-8 字节数、词池去重前后规模、候选位置、遗漏概念与历史词去向；CSV 逐条显示“完整短语｜来源｜适用理由｜前台位置｜后台词｜遗漏词｜排除原因”。报告只放 `internal/`，不改变买家 Excel 的工作表和文案。历史包对比不会修改输入；需要将核实后的历史词及删除理由同步到当前包，再运行最终校验。工具不生成新词、不证明真实来源或研究充分性，不替代 `validate_listing_package.py` 与语言/产品适用性复核。

逐站处理缺失概念、未审词元及无理由删除的历史词；以实际精确覆盖复核。

### 采集与异常

使用运营任务注入的卖家精灵账号和带 Playwright 的 Python 运行 `scripts/collect_sellersprite_keywords.py --request US:B012345678 --out internal/sellersprite-keywords.json`，按实际站点和 ASIN 改参数，可重复 `--request`。服务器当前可用 `/home/ubuntu/chenyu/chenyu-crawler/.venv/bin/python`。未发现账号先核对任务环境与管理员配置的凭据注入状态，不直接跳过；共享浏览器与登录失败处理遵守入口 Skill 的会话规则。

季节性商品先从原任务、参考商品用途和目标市场的节日时间核对历史旺季，优先用员工已验证的月份。按查询年份的实际节日日期判断，并考虑参考商品的上架时间。在同一次反查为对应站点和 ASIN 指定备用月份，如 `--request US:B012345678 --seasonal-month US:B012345678=2026-03`。有多个有依据的月份时可重复传入，按相关性排序。脚本只在最近 30 天的同站点、同商品结果明确无数据时顺序查历史，拿到第一个可核验结果就停止。分别记录无数据、月份不可用、查询超时和登录或人工验证受阻，遇超时或验证受阻时按共享会话流程处理。

先核对原任务已有的历史词表、导出表或含 ASIN 和关键词明细的截图。取得可核验历史明细后在原任务保存实际月份、站点、原 ASIN 和词表，直接复用资料并按原稿、站点及交付要求继续完成 Listing。页面只显示流量词计数时，打开对应月份的关键词明细继续核对。核对已有证据和可查旺季月份后仍有缺项，只提示员工补实际缺少的商品链接、反查明细或产品事实。

页面或网络失败可重试查询并补查同站点竞品；登录失败停止自动提交密码。美国站数据只作欧洲站语义候选，不声称当地搜索量。已有真实标题/反查来源和产品事实时可以采用准确 AI 本地化词继续交付；仅当缺乏可靠产品及来源依据时暂停受影响站点的 Search Terms，说明具体缺口。不在 Excel 写臆测词或“待验证”。

## 原词 → 本地候选 → 搜索证据

1. 收集全部有效参考标题和卖家精灵真实反查中的相关产品短语，保留原词、来源 ASIN、站点与语言。不能只取第一条标题或一个反查词就停止。优先自然搜索词；其他流量类型保留原标签，确认本品适用性后也可贡献候选，不把广告流量说成自然流量。
2. 用 AI 将英文或其他外语原词翻译、改写为目标站点的自然商品称呼，兼顾当地同义称呼和具体长尾组合。同一原词可生成多个语义成立的候选，分别审核；不要只逐字翻译，也不要添加原词及本品事实没有的结构、材质、用途或人群。当地买家确实使用的借词可以保留，需记录当地使用依据。
3. 以完整短语是否准确描述本品为主；当地搜索只辅助核对有歧义的叫法，不要求每个候选搜索或搜满 20 条，不以 70%/40% 集中度筛词。已执行搜索时保留实际查询词与证据文件/URL。不要把英文原词在法国站的低匹配率当作法语翻译词的结果，不能把未查询计为 0 个相关结果。来源为 US 不代表没有可用法语词；缺少 FR 搜索量只意味着不能声称 FR 搜索量，不是排除理由。
4. 对完整候选短语判定产品相关性和具体程度，再做前台去重。譬如英文 `deer antler headband` 可先生成法语 `serre tête bois de cerf`，再根据产品和当地证据考虑其他自然称呼；示例须根据实际产品和来源确认适用性，不要求逐个长尾通过搜索集中度门槛。不能用单独的 `chevreuil` 的搜索结果代替完整产品短语的核查。
5. Search Terms 上限 249 UTF-8 字节，无最低目标。先审完整短语的成品购买意图，再审前台去重后实际保留的词，删除偏向原材料、其他商品、宽泛品类或失去含义的词。允许把来源充分的准确短字段交付；前台已覆盖全部精准候选时允许留空。

## 当前版本的记录与交付检查

当前新写和重做使用 `search_term_policy_version=5` 与 `source_mapping_version=2`。完整接口见 `analysis-contract.md`；旧业务包可按原版本只读复核。

每个 `search_term_audits` 条目都保留以下字段（原有 ASIN、来源类型、自然结果数量、相关性与决定字段继续保留）：

```json
{
  "source_phrase": "deer antler headband",
  "source_language": "en",
  "target_language": "fr",
  "localization_method": "ai",
  "phrase": "serre tête bois de cerf",
  "search_marketplace": "FR",
  "search_query": "serre tête bois de cerf",
  "search_evidence": "internal/fr-serre-tete-bois-de-cerf-results.json"
}
```

- `source_phrase` 是实际来源原文；标题来源必须能在所指 ASIN 的标题中找到。卖家精灵原词对照实际反查文件，不伪造来源。
- `phrase` 始终保存待验证的目标语言完整短语；`source_language` 使用两位语言代码，`target_language` 为 de/fr/it/es/en。来源语言不同须 `localization_method=ai`；原词原样保留时需 `localization_note` 说明当地借词依据，不能借此保留不自然英文。
- `search_query` 对应此候选，`search_marketplace` 为目标站点，`search_evidence` 指向实际读取的证据。多个变体共用相同证据时可复用记录。脚本检查字段对应，语义、翻译和证据真实性必须另行复核。
- 排除候选记录具体原因及原词：front_end_covered、product_mismatch、low_relevance、byte_limit 或 low_incremental_value（去重后只剩泛词或歧义词）。

## 实际词元复核

所有用户参考 ASIN 保存在 title_candidate_audit.all_user_references。对每个采用候选验证 retained_tokens 和 intent_reason；引用标题的反查词同时记录当地表达、来源站点和原词。

短字段可直接交付。补查由遗漏概念触发。

## 先保留产品概念，再翻译和选词

从每条有效标题及相关反查词中分别提取产品称呼、结构/形状、主题/图案、风格和适用属性，不把含多个有效概念的长句压成一个通用品名。只提取来源实际包含且适用于本品的维度，不凑固定类别或数量。`Big Candy Hoop Dangle Earrings` 中的圈形、糖果主题和垂挂是不同概念；翻译成“圈形耳环”不算覆盖了其他概念。

顶层 `search_term_concepts` 保存 `{id, source_phrase, meaning}`，每项对应一个最小有用概念；所有站点/变体的审核项用 `concept_id` 关联，每个概念都须有目标语言候选或明确排除决定。一个概念可以贡献多个自然的当地同义称呼；AI 翻译成立且产品适用即可，不要求每个同义表达另有当地标题逐字命中。先完成这个词池，再做前台去重；前台覆盖了“耳环”，不意味着“糖果主题耳环”中的主题词也已覆盖。

### 相关性分两类依据

- `relevance_basis=organic_results`：按真实当地搜索记录数量与比例，high/medium/low 仅描述集中度，不控制采用。只要短语准确描述本品且来源明确，低比例仍可采用；比例不代表搜索量。
- `relevance_basis=source_product_match`：这是无需额外当地搜索的常用路径：真实参考原词及本品事实支持的产品称呼、主题、结构和自然同义表达都可以采用，不限于少数特殊长尾。保存 `relevance_fact_ids`、`source_evidence`、`product_match_reason`、`specificity=product_specific`（精准词）或 `related_broad`（相关泛词）和 `local_volume_claimed=false`。需说明完整短语如何准确描述本品，不能只绑定一个事实编号。
- 搜索结果明确指向另一产品/用途时不可通过第二类依据强行采用。`search_intent` 只允许 `same_product` 或 `not_measured`；已搜索则保留真实统计，不能为了过关改数。未做当地搜索则 `relevance_band=not_measured`，数量留 null，不声称“前20条已核实”或当地高流量。
- 第二类依据允许对已确认的条纹、糖果主题、扭转等具体概念进行自然本地化，不意味着允许写来源没有的属性，可用 AI 扩展自然同义词，不要求每个表达在来源中逐字出现。

### 完整研究与重做对比

先从原始搜索文件自动生成查询清单，避免只检查最终选中的候选：

```sh
python scripts/collect_search_query_inventory.py internal --out internal/query-inventory.json
```

把结果原样写入顶层 `search_query_inventory`。每条已保存的当地查询必须有对应审核，或在 listing 的 `search_query_exclusions` 写 `{query, reason, detail}`；原因使用 `front_end_covered`、`product_mismatch`、`low_relevance`、`byte_limit` 或 `invalid_capture`，明确具体排除依据；集中度低本身不构成排除依据。不能只留一个“其余不相关”的总说明。原始文件不采用工具格式时先转换事实记录，不能留空清单掩盖已执行的查询。

重做时把原版词填入每条 listing 的 `previous_search_terms`，逐词检查：仍适用的保留，已进入前台的去重，不再适用的在 `previous_term_exclusions` 中记录 `{term, reason, detail}`（原因 product_mismatch/low_relevance/byte_limit）。同时检查原版完整短语的概念，不能只换一组同义词就声称“扩词完成”。输出内部对比包含原字节数、新字节数、新增词与有理由删除词；有价值的来源尚未处理时继续补查，而不是宣布无法达到长度目标。

### 装填与复核

将精准候选以 {phrase, retained_tokens, intent_reason} 交给 scripts/pack_search_terms.py。先去除前台词、停用词，在剩余词中逐个判断新增价值。相关泛词按具体原因排除；精准候选按实际检索意图排序，使用 249 UTF-8 字节上限。
