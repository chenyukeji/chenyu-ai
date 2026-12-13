"""Aggregate human-verified Amazon A+ observations, with traceable denominators."""
import argparse
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path


def checked(sample, features):
    asin = sample['asin']
    if not re.fullmatch('[A-Z0-9]{10}', asin) or not re.fullmatch('[A-Z]{2}', sample['site']):
        raise ValueError(f'Invalid ASIN or site {asin}')
    date.fromisoformat(sample['date'])
    for key in ('category', 'url', 'family', 'template'):
        if not sample[key].strip():
            raise ValueError(f'Missing {key} for {asin}')
    signal = sample.get('signal')
    if signal is not None:
        if signal['kind'] not in ('rank', 'purchases') or not signal['scope'].strip():
            raise ValueError(f'Missing category or period for {asin}')
        if type(signal['value']) is not int or signal['value'] < 1:
            raise ValueError(f'Invalid sales evidence for {asin}')
    for key, observation in sample['observations'].items():
        if key not in features or type(observation['seen']) is not bool or not observation['note'].strip():
            raise ValueError(f'Invalid observation {asin} {key}')


def components(samples):
    """Collapse overlapping product families and reused designs transitively."""
    parents = list(range(len(samples)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    first = {}
    for i, sample in enumerate(samples):
        for key in ('asin', 'family', 'template'):
            token = key, sample[key].strip().casefold()
            parents[root(i)] = root(first.setdefault(token, i))
    groups = defaultdict(list)
    for i, sample in enumerate(samples):
        groups[root(i)].append(sample)
    return list(groups.values())


def identity(row):
    return row['site'] + '-' + row['asin']


def brand_name(row):
    brand = row.get('brand', '').strip().casefold()
    return '' if brand in ('unknown', 'generic', 'unbranded', 'n/a', '未知', '无品牌') else brand


def count_feature(key, groups):
    votes = defaultdict(list)
    reasons = defaultdict(list)
    for group in groups:
        known = [r for r in group if key in r['observations']]
        values = {r['observations'][key]['seen'] for r in known}
        ids = sorted(map(identity, group))
        if len(values) != 1:
            reasons['conflict' if values else 'unknown'].append(ids)
            continue
        seen = values.pop()
        reasons['yes' if seen else 'no'].append(sorted(map(identity, known)))
        # A design reused by several brands cannot prove independent adoption.
        brands = {brand_name(r) for r in known} - {''}
        if len(brands) == 1:
            votes[brands.pop()].append(seen)
    hits = len(reasons['yes'])
    n = hits + len(reasons['no'])
    supporting = sorted(k for k, v in votes.items() if any(v))
    balanced = sum(sum(v) / len(v) for v in votes.values()) / len(votes) if votes else None
    if n == 0:
        tier = '未核实'
    elif hits == 0:
        tier = '未见'
    elif len(supporting) < 2:
        tier = '个例或品牌证据不足'
    elif hits * 2 > n and balanced > 0.5 and len(supporting) >= 3:
        tier = '优先验证'
    else:
        tier = '跨品牌候选'
    return dict(feature=key, hits=hits, known=n, groups=len(groups), supporting_brands=supporting,
                known_brands=len(votes), brand_mean=balanced, tier=tier, evidence=dict(reasons))


def aggregate(data, site=None, category=None, *, reference=False):
    features = data['features']
    if not features or any(not re.fullmatch(r'(image|label|copy)\.[a-z0-9_]+', k) for k in features):
        raise ValueError('Define image.*, label.* or copy.* observations')
    selected = []
    ids = set()
    for row in data['samples']:
        checked(row, features)
        if identity(row) in ids:
            raise ValueError('Choose one snapshot per site and ASIN: ' + identity(row))
        ids.add(identity(row))
        if (site and row['site'] != site) or (category and row['category'] != category):
            continue
        if (row.get('signal') is None) == reference:
            selected.append(row)
    groups = components(selected)
    results = [count_feature(k, groups) for k in features]
    order = ['优先验证', '跨品牌候选', '个例或品牌证据不足', '未见', '未核实']
    results.sort(key=lambda r: (order.index(r['tier']), -len(r['supporting_brands']),
                                -(r['brand_mean'] or 0), -r['hits'], r['feature']))
    return dict(site=site, category=category, reference=reference, samples=len(selected),
                groups=len(groups), brands=len({brand_name(r) for r in selected} - {''}),
                features=features, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--site')
    parser.add_argument('--category')
    parser.add_argument('--reference', action='store_true', help='Only supplemental samples without sales signals')
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8-sig'))
    if not args.site or not args.category:
        parser.error('Specify --site and --category. Use ALL explicitly for a cross-market or cross-category check.')
    result = aggregate(data, None if args.site == 'ALL' else args.site,
                       None if args.category == 'ALL' else args.category, reference=args.reference)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
