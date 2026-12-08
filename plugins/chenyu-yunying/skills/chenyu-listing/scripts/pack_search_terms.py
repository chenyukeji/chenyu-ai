"""Pack reviewed, priority-ordered product phrases into the UTF-8 byte budget.

This utility does not judge relevance or translate phrases. Supply only candidates
already reviewed against the product and their sources, best candidates first.
Current packages review the exact tokens remaining after front-end deduplication.
The older byte-target packing format is available for historical inputs.
"""
import argparse
import json
from pathlib import Path
from validate_listing_package import SEARCH_TERMS_STOP_WORDS, words, visible_source_text


def pack(marketplace, front_end, candidates, limit=249, broad_candidates=None):
    if marketplace not in SEARCH_TERMS_STOP_WORDS:
        raise ValueError('Unsupported marketplace')
    if type(limit) is not int or not 1 <= limit <= 249:
        raise ValueError('Byte limit must be between 1 and 249')
    front_tokens = set(words(visible_source_text(front_end)))
    covered = front_tokens | SEARCH_TERMS_STOP_WORDS[marketplace]
    tokens, decisions = [], []
    precise_bytes = 0
    for specificity, pool in (('product_specific', candidates), ('related_broad', broad_candidates or [])):
        for phrase in pool:
            if not isinstance(phrase, str) or not words(phrase):
                raise ValueError('Candidates must be non-empty phrases')
            incremental = list(dict.fromkeys(t for t in words(phrase) if t not in covered))
            new = [t for t in incremental if t not in tokens]
            combined = ' '.join(tokens + new)
            if specificity == 'related_broad' and len(' '.join(tokens).encode('utf-8')) >= min(240, limit):
                decision, reason = 'exclude', 'fallback_not_needed'
            elif not incremental:
                decision, reason = 'exclude', 'front_end_covered'
            elif len(combined.encode('utf-8')) > limit:
                decision, reason = 'exclude', 'byte_limit'
            else:
                tokens.extend(new)
                decision, reason = 'adopt', None
            decisions.append({'phrase': phrase, 'specificity': specificity, 'decision': decision, 'exclusion_reason': reason,
                              'front_end_tokens': list(dict.fromkeys(t for t in words(phrase) if t in front_tokens)),
                              'incremental_tokens': incremental,
                              'added_tokens': new if decision == 'adopt' else []})
        if specificity == 'product_specific':
            precise_bytes = len(' '.join(tokens).encode('utf-8'))
    result = ' '.join(tokens)
    return {'search_terms': result, 'characters': len(result), 'utf8_bytes': len(result.encode('utf-8')),
            'remaining_bytes': limit - len(result.encode('utf-8')),
            'precise_utf8_bytes': precise_bytes,
            'broad_added_tokens': [t for d in decisions if d['specificity'] == 'related_broad' for t in d['added_tokens']],
            'decisions': decisions}


def pack_reviewed(marketplace, front_end, candidates, limit=249):
    """Pack only the incremental tokens explicitly accepted for this market."""
    if marketplace not in SEARCH_TERMS_STOP_WORDS or type(limit) is not int or not 1 <= limit <= 249:
        raise ValueError('Invalid marketplace or byte limit')
    covered = set(words(visible_source_text(front_end))) | SEARCH_TERMS_STOP_WORDS[marketplace]
    emitted, decisions = [], []
    for row in candidates:
        if not isinstance(row, dict) or not isinstance(row.get('phrase'), str) or not words(row['phrase']):
            raise ValueError('Expected a reviewed candidate phrase')
        phrase = row['phrase']
        kept = row.get('retained_tokens')
        available = set(words(phrase)) - covered
        if (not isinstance(kept, list) or any(not isinstance(t, str) or t not in available for t in kept)
                or not str(row.get('intent_reason') or '').strip()):
            raise ValueError(f'Invalid retained_tokens or intent_reason: {phrase}')
        new = [t for t in dict.fromkeys(kept) if t not in emitted]
        if row.get('specificity', 'product_specific') != 'product_specific':
            reason = 'low_relevance'
        elif not kept:
            reason = 'low_incremental_value' if available else 'front_end_covered'
        elif len(' '.join(emitted + new).encode('utf-8')) > limit:
            reason = 'byte_limit'
        else:
            reason = None
            emitted.extend(new)
        decisions.append({**row, 'decision': 'exclude' if reason else 'adopt', 'exclusion_reason': reason,
                          'added_tokens': [] if reason else new})
    result = ' '.join(emitted)
    return {'search_terms': result, 'utf8_bytes': len(result.encode('utf-8')), 'characters': len(result),
            'remaining_bytes': limit - len(result.encode('utf-8')), 'decisions': decisions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON: marketplace, front_end, candidates (priority ordered)')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8-sig'))
    if data.get('search_term_policy_version', 5) == 5:
        result = pack_reviewed(data['marketplace'], data['front_end'], data['candidates'])
    else:
        result = pack(data['marketplace'], data['front_end'], data['candidates'],
                      broad_candidates=data.get('broad_candidates'))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    print(f"{result['utf8_bytes']}/249 UTF-8 bytes: {args.out}")


if __name__ == '__main__':
    main()
