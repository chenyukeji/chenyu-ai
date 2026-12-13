# Chenyu Amazon AI OS

This repository packages role-based Amazon workflows as portable plugins for company employees.

## Route requests

- Full Amazon image-set production belongs to `plugins/chenyu-meigong/skills/chenyu-zuotu`.
- Precise local image retouching belongs to `plugins/chenyu-meigong/skills/chenyu-jingxiu`.
- Mixed creative requests enter `plugins/chenyu-meigong/skills/chenyu-meigong`.
- Operations requests enter `plugins/chenyu-yunying/skills/chenyu-yunying`.
- Competitor Listing and image research belongs to `plugins/chenyu-yunying/skills/chenyu-jingpin`.
- Listing writing belongs to `plugins/chenyu-yunying/skills/chenyu-listing`.
- Image brief planning belongs to `plugins/chenyu-yunying/skills/chenyu-zuotuyaoqiu`.
- Evidence-based A+ copy and image style analysis across sellers belongs to `plugins/chenyu-yunying/skills/chenyu-aplus-fengge`.
- A+ module and image brief planning belongs to `plugins/chenyu-yunying/skills/chenyu-aplusyaoqiu`.
- Product video briefs and reviews belong to `plugins/chenyu-yunying/skills/chenyu-shipinyaoqiu`.
- Advertising skill chenyu-guanggao is planned, not implemented.
- Mixed Amazon development requests and automatic workflow selection enter `plugins/chenyu-kaifa/skills/chenyu-kaifa`.
- Amazon product-discovery requests enter `plugins/chenyu-kaifa/skills/chenyu-xuanpin`.
- One-product-per-workbook Amazon development documents belong to `plugins/chenyu-kaifa/skills/chenyu-kaifawendang`.
- 1688 supplier facts and attribute-matched images through authorized Lingxing parsing belong to `plugins/chenyu-kaifa/skills/chenyu-gongyingshang`.
- Lingxing product onboarding and SKU/MSKU pairing templates belong to `plugins/chenyu-cangku/skills/chenyu-lingxing-luru`.
- Amazon commercial invoice generation belongs to operations: `plugins/chenyu-yunying/skills/chenyu-invoice`.
- Carton-marking photos to carrier shipping invoices belong to `plugins/chenyu-wuliu/skills/chenyu-xiangmai-fapiao`.

## Packaging

- Each directory directly under `plugins/` is an independent employee-facing plugin.
- Each plugin root contains `plugin.json` and `skills/`.
- Add MCP servers, apps, or standalone agents only to the plugin that owns them and only when there is a real implementation.

## GitHub synchronization

- The user has authorized automatic commits and pushes for completed repository changes. After validation, commit the task-related changes and push them without waiting for a separate reminder; leave unrelated edits and generated business files out of the commit.
- Treat the GitHub `main` branch as the single source of truth for plugin source, rules, tests, manifests, and the repository marketplace.
- Before changing a plugin, fetch the current remote branch and reconcile it with the local checkout without discarding unrelated work.
- After changing a plugin, bump its plain `major.minor.patch` version in both `plugin.json` and `.codex-plugin/plugin.json`, validate the affected Skill and plugin, run relevant tests, commit the source change, and push it to GitHub before considering the work complete. The website displays the version with a leading `v`; do not add Codex timestamp suffixes.
- Keep the two plugin manifest versions equal; Codex reads the root manifest when choosing an installed cache path.
- Reinstall or refresh local plugin caches only from the same committed source that was pushed to GitHub. Do not leave an installed plugin ahead of or behind the repository source.
- The server timer in `deploy/chenyu-plugin-sync.timer` checks GitHub `main` every day at local midnight and runs `scripts/sync_remote_plugins.py`. It validates new manifests before a fast-forward, refreshes installed caches, and leaves dirty or divergent checkouts untouched. The website reads the checkout directly. At 00:10 Asia/Shanghai, an open admin page calls the same server sync workflow and reuses the midnight result if it already succeeded; other pages refresh displayed capabilities once daily.
- After verifying the new installation, remove obsolete installed Codex cache versions and old copied plugin or Skill backups. Website workers pin Git plugin snapshots under `chenyu-runtime/plugin-releases/` for each execution; keep snapshots referenced by running or recovering jobs until the final job finishes. Workers automatically delete unreferenced old snapshots. These execution snapshots are not editable development sources.
- Plugin activation and task version selection share `chenyu-runtime/plugin-releases/.lock`. New task submissions remain open during publication. Use `scripts/sync_remote_plugins.py` to activate releases; do not update the live plugin checkout outside this lock once workers use version pinning. The first migration defers activation while legacy jobs still read the shared source tree.
- Verify after pushing that local `HEAD`, its upstream branch, and the remote branch resolve to the same commit. If pushing or verification fails, report the repository as unsynchronized instead of claiming completion.
- Generated business outputs remain under `outputs/`. Distribution archives under `dist/` are derived release artifacts, not source files; regenerate them from a tagged or committed source and publish them as GitHub release assets when they need to be distributed.

## Output storage

- Generated business artifacts belong under `<chenyu-ai>/outputs/<plugin-name>/<deliverable-part>/<YYYY-MM-DD_product-short-name>/` unless the user explicitly chooses another destination.
- Reuse the same dated task-folder name across deliverable parts of one request. If that folder already exists for a new run, append `_02`, `_03`, and so on instead of overwriting it.
- Do not create empty output folders for read-only work, and never write task outputs into plugin source, installed plugin caches, or distribution ZIP files.

