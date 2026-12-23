#!/usr/bin/env python3
"""Check the active RIA review's declared source hashes, without changing files.
Exit 0: declared sources match (NOT release approval); 2: drift; 3: evidence
invalid/missing; 4: observed files changed during the check. Stdlib only.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

REQUIRED = {'pcb/ria.kicad_pcb', 'pcb/ria.kicad_sch', 'pcb/ria.kicad_pro'}
SCOPE = ('Only the active progress.json source_sha256 list is checked. Matching '
         'hashes do not validate DRC, connectivity, BOM/CPL, quotes, firmware, '
         'unlisted dependencies, hardware operation, or manufacturing readiness.')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

class EvidenceError(ValueError):
    pass

class Snapshot:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.observed = {}

    def path(self, relative):
        p = self.root / relative
        resolved = p.resolve()
        if not resolved.is_relative_to(self.root):
            raise EvidenceError('path escapes repository: ' + str(relative))
        return p, resolved

    def read(self, relative):
        if relative in self.observed:
            return self.observed[relative][1]
        p, target = self.path(relative)
        try:
            data = p.read_bytes()
        except FileNotFoundError:
            data = None
        self.observed[relative] = (target, data)
        return data

    def required(self, relative):
        data = self.read(relative)
        if data is None:
            raise EvidenceError('missing evidence file: ' + relative)
        return data

    def changed(self):
        changed = []
        for name, (old_target, old_bytes) in self.observed.items():
            try:
                p, target = self.path(name)
                try:
                    now = p.read_bytes()
                except FileNotFoundError:
                    now = None
                same = target == old_target and now == old_bytes
            except (OSError, EvidenceError):
                same = False
            if not same:
                changed.append(name)
        return changed


def invalid_constant(value):
    raise EvidenceError('invalid JSON constant: ' + value)


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise EvidenceError('duplicate JSON key: ' + key)
        out[key] = value
    return out


def visible_markdown(text):
    # This is a conservative local-link convention, not a general Markdown parser.
    text = re.sub(r'<!--(?:.*?-->|.*\Z)', '', text, flags=re.S)
    lines = []
    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        if not re.match(r'^( {4}|\t)', line):
            lines.append(line)
    return re.sub(r'(`+).*?\1', '', ''.join(lines), flags=re.S)


def active_review(root, text):
    # Deliberately narrow convention: one unique local review link in the intro.
    # Do not guess the largest cost-down number or scan historical sections.
    intro = re.split(r'^ {0,3}##\s+', visible_markdown(text), maxsplit=1, flags=re.M)[0]
    targets = set()
    if re.search(r'(?<!\\)\][ \t]*\[', intro) or re.search(r'^ {0,3}\[[^\]\n]+\]:', intro, re.M):
        raise EvidenceError('reference-style intro links unsupported; use inline review link')
    for raw in re.findall(r'(?<!\\)(?<!!)\[[^\]\n]*\]\(([^)\n]*)\)', intro):
        match = re.fullmatch(r'(?:<([^>]+)>|([^\s<>]+))(?:\s+(?:"[^"\n]*"|\'[^\'\n]*\'))?\s*', raw.strip())
        if not match:
            if 'review.md' in raw:
                raise EvidenceError('unsupported active review link syntax: ' + raw)
            continue
        raw = match[1] or match[2]
        u = urlsplit(raw.strip('<>'))
        if u.scheme or u.netloc:
            continue
        path = unquote(u.path)
        if not path.endswith('/review.md'):
            continue
        if u.query or Path(path).is_absolute():
            raise EvidenceError('unsupported active review link: ' + raw)
        resolved = (root/'pcb'/path).resolve()
        if not resolved.is_relative_to(root/'build'/'charge-review'):
            raise EvidenceError('active review is outside build/charge-review')
        lexical = Path(os.path.normpath(root/'pcb'/path))
        if not lexical.is_relative_to(root/'build'/'charge-review'):
            raise EvidenceError('active review path is outside build/charge-review')
        targets.add(lexical.relative_to(root).as_posix())
    if len(targets) != 1:
        raise EvidenceError('expected one unique review link before first ## heading; found ' + str(len(targets)))
    return targets.pop()


def validate_manifest(progress, selected):
    if not isinstance(progress, dict):
        raise EvidenceError('progress.json must be an object')
    if progress.get('canonical_board') != 'pcb/ria.kicad_pcb':
        raise EvidenceError('canonical_board must be pcb/ria.kicad_pcb')
    if progress.get('current_review') != Path(selected).name:
        raise EvidenceError('current_review does not identify selected review.md')
    sources = progress.get('source_sha256')
    if not isinstance(sources, dict) or not sources:
        raise EvidenceError('source_sha256 must be a nonempty object')
    if not REQUIRED.issubset(sources):
        raise EvidenceError('required source hashes missing: ' + ', '.join(sorted(REQUIRED-sources.keys())))
    for name, digest in sources.items():
        if (not isinstance(name, str) or not name or '\\' in name or
                Path(name).is_absolute() or '..' in Path(name).parts or
                Path(name).as_posix() != name):
            raise EvidenceError('source path must be normalized repository-relative: ' + repr(name))
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', digest):
            raise EvidenceError('invalid SHA-256 for ' + name)
    return sources


def inspect(repo, snapshot_type=Snapshot):
    snap = snapshot_type(repo)
    out = {'checked_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'scope': SCOPE, 'manufacturing_approval': False}
    exit_code = 3
    try:
        selected = active_review(snap.root, snap.required('pcb/review.md').decode('utf-8'))
        out['active_review'] = selected
        snap.required(selected)
        progress_path = str(Path(selected).with_name('progress.json'))
        progress = json.loads(snap.required(progress_path), object_pairs_hook=unique_object, parse_constant=invalid_constant)
        sources = validate_manifest(progress, selected)
        out['progress_timestamp_utc'] = progress.get('timestamp_utc')
        rows = []
        for name, expected in sorted(sources.items()):
            data = snap.read(name)
            actual = sha(data) if data is not None else None
            rows.append({'path': name, 'expected': expected.lower(), 'actual': actual,
                         'status': 'missing' if actual is None else 'match' if actual == expected.lower() else 'drift'})
        out['declared_sources'] = rows
        out['source_count'] = len(rows)
        out['matched_count'] = sum(r['status'] == 'match' for r in rows)
        out['changes'] = [r for r in rows if r['status'] != 'match']
        out['declared_sources_match'] = not out['changes']
        out['reported_flags_not_revalidated'] = {k:progress[k] for k in
            ('routing_complete','powered_qualification','manufacturing_release','fabrication_ready') if k in progress}
        out['status'] = 'declared_sources_match' if not out['changes'] else 'source_drift'
        exit_code = 0 if not out['changes'] else 2
        if any(r['status'] == 'missing' for r in rows):
            out['status'] = 'missing_source_inputs'
            exit_code = 3
    except (EvidenceError, OSError, ValueError, TypeError) as exc:
        out.update(status='evidence_error', declared_sources_match=False, error=str(exc))
    changed = snap.changed()
    out['inputs_changed_during_check'] = changed
    out['observed_input_sha256'] = {n:sha(b) if b is not None else None for n, (_, b) in sorted(snap.observed.items())}
    if changed:
        out.update(status='unstable_snapshot', declared_sources_match=False)
        exit_code = 4
    out['exit_code'] = exit_code
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('repo', nargs='?', type=Path, default=Path(__file__).resolve().parent.parent)
    p.add_argument('--json', action='store_true', help='print complete machine-readable evidence')
    a = p.parse_args()
    r = inspect(a.repo)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(r['status'] + ': ' + r.get('active_review', 'no active review selected'))
        if 'source_count' in r:
            print(f"{r['matched_count']}/{r['source_count']} declared sources match.")
        for x in r.get('changes', []):
            print(f"{x['status']}: {x['path']}")
        if r.get('error'): print(r['error'])
        if r['inputs_changed_during_check']:
            print('Changed during check: ' + ', '.join(r['inputs_changed_during_check']))
        print(SCOPE)
    return r['exit_code']

if __name__ == '__main__':
    raise SystemExit(main())
