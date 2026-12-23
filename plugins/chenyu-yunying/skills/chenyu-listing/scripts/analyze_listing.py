"""Deterministic evidence checks, not semantic review or publication approval."""
import argparse
import html
import json
import re
import unicodedata
from pathlib import Path

from validate_listing_package import bullet_depth, valid_short_bullet_review


def tokens(text):
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFC', text).casefold(), re.UNICODE)


def contains(text, phrase):
    hay, needle = tokens(text), tokens(phrase)
    return bool(needle) and any(hay[i:i+len(needle)] == needle for i in range(len(hay)-len(needle)+1))


def visible_text(value):
    text = re.sub(r'(?i)<\s*br\s*/?\s*>', ' ', str(value))
    text = re.sub(r'(?i)</\s*p\s*>', ' ', text)
    return html.unescape(re.sub(r'<[^>]*>', ' ', text))


def fields(record):
    return {'title': record.get('title', ''),
            'item_highlights': record.get('item_highlights', ''),
            **{'bullet_' + str(i+1): v for i, v in enumerate(record.get('bullets', []))},
            'description': visible_text(record.get('description', ''))}


def analyze(data):
    competitors = data.get('competitors', [])
    keywords = data.get('keywords', [])
    listings = data.get('listings', [])
    facts = {f['id']: f for f in data.get('facts', []) if isinstance(f, dict) and f.get('id')}
    frequency, reviews = [], []
    for kw in keywords:
        market = kw['marketplace']
        phrases = [kw['phrase']] + kw.get('aliases', [])
        candidates = [c for c in competitors if c['marketplace'] == market and c.get('status') in ('complete', 'partial')
                      and any(fields(c).values())]
        groups = {c['product_group'] for c in candidates}
        exact, semantic = set(), set()
        field_groups = {
            f: set() for f in ('title', 'item_highlights', 'bullets', 'description')
        }
        evidence = []
        for c in candidates:
            for f, v in fields(c).items():
                if v:
                    field_groups['bullets' if f.startswith('bullet_') else f].add(
                        c['product_group']
                    )
                if contains(v, kw['phrase']):
                    exact.add(c['product_group'])
                matches = [p for p in phrases if contains(v, p)]
                if matches:
                    semantic.add(c['product_group'])
                    evidence.append({'competitor': c['id'], 'field': f, 'phrases': matches})
        frequency.append({'marketplace': market, 'phrase': kw['phrase'], 'exact_groups': len(exact),
                          'semantic_groups': len(semantic), 'sample_groups': len(groups),
                          'field_sample_groups': {k: len(v) for k, v in field_groups.items()}, 'evidence': evidence})
    for listing in listings:
        fs = fields(listing)
        st = listing.get('search_terms', '')
        all_text = '\n'.join([*fs.values(), st])
        issues, warnings, overlaps = [], [], []
        for brand in data.get('brands', []):
            if contains(all_text, brand):
                issues.append('Known brand candidate: ' + brand)
        if re.search(r'\[(?:marque|brand|品牌)\]', all_text, re.I):
            issues.append('Brand placeholder')
        if re.search(r'\bB0[A-Z0-9]{8}\b', all_text, re.I):
            issues.append('ASIN-like token')
        if len(listing.get('bullets', [])) != 5:
            issues.append('Bullet count is not default five; verify category/user requirements')
        limits = data.get('limits', {}).get(listing['marketplace'], {})
        lengths = {
            'title_chars': len(fs['title']),
            'item_highlights_chars': len(fs['item_highlights']),
            'search_terms_bytes': len(st.encode('utf-8')),
        }
        short_reviews = listing.get('short_bullet_reviews', {})
        for index, bullet in enumerate(listing.get('bullets', []), 1):
            match = re.search(r'】\s*(.*)$', str(bullet), re.S)
            body = re.sub(r'\s+', ' ', match.group(1) if match else str(bullet)).strip()
            lengths[f'bullet_{index}_body_chars'] = len(body)
            _, issue = bullet_depth(body)
            review = short_reviews.get(f'bullet_{index}') if isinstance(short_reviews, dict) else None
            if issue and not valid_short_bullet_review(review, listing.get('variant_id'), competitors, facts):
                warnings.append(
                    f'bullet_{index}_body_chars: {len(body)} ({issue}); expand with applicable source details '
                    'or record the reason for keeping the shorter point'
                )
        if lengths['title_chars'] > 75:
            issues.append(f'title_chars: {lengths["title_chars"]} exceeds 75')
        if lengths['item_highlights_chars'] > 125:
            issues.append(
                f'item_highlights_chars: {lengths["item_highlights_chars"]} exceeds 125'
            )
        for name, count in lengths.items():
            if name in limits and count > limits[name]:
                issues.append(f'{name}: {count} exceeds {limits[name]}')
        for c in competitors:
            if c['marketplace'] != listing['marketplace'] or c.get('status') not in ('complete', 'partial'):
                continue
            source_grams = set()
            for v in fields(c).values():
                ts = tokens(v)
                source_grams.update(tuple(ts[i:i+8]) for i in range(len(ts)-7))
            for f, v in fs.items():
                ts = tokens(v)
                found = sorted({tuple(ts[i:i+8]) for i in range(len(ts)-7)} & source_grams)
                if found:
                    overlaps.append({'competitor': c['id'], 'field': f, 'phrases': [' '.join(x) for x in found]})
        selected = {unicodedata.normalize('NFC', str(value)).casefold()
                    for value in listing.get('title_keywords', [])}
        coverage = []
        for keyword in keywords:
            if keyword['marketplace'] != listing['marketplace']:
                continue
            forms = [keyword['phrase'], *keyword.get('aliases', [])]
            matches = {field: [form for form in forms if contains(value, form)]
                       for field, value in fs.items()}
            coverage.append({
                'phrase': keyword['phrase'],
                'selected_for_title': unicodedata.normalize(
                    'NFC', str(keyword['phrase'])
                ).casefold() in selected,
                'exact_locations': [field for field, value in fs.items()
                                    if contains(value, keyword['phrase'])],
                'semantic_locations': [field for field, values in matches.items() if values],
                'matched_forms': {field: values for field, values in matches.items() if values},
            })
        reviews.append({'marketplace': listing['marketplace'], 'variant_id': listing.get('variant_id'),
                        'lengths': lengths,
                        'unverified_limits': [
                            k for k in ('title_chars', 'item_highlights_chars',
                                        'search_terms_bytes') if k not in limits
                        ],
                        'issues': issues, 'warnings': warnings, 'overlap_review': overlaps, 'coverage': coverage,
                        'semantic_review_required': True})
    return {'keyword_frequency': frequency, 'listing_reviews': reviews}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    result = analyze(json.loads(a.input.read_text(encoding='utf-8-sig')))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(str(a.out.resolve()))


if __name__ == '__main__':
    main()
