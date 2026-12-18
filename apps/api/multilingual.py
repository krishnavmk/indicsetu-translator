"""Conservative, request-local routing. No text cache or model placeholders."""
from __future__ import annotations
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

DEFAULT_TERMS = ('REST API', 'React Native', 'JavaScript', 'TypeScript', 'Node.js',
                 'PostgreSQL', 'Firebase', 'GitHub', 'HTTP', 'JSON', 'Docker', 'API')
SCRIPT_LANG = {'KANNADA': 'kan_Knda', 'TAMIL': 'tam_Taml', 'TELUGU': 'tel_Telu',
               'MALAYALAM': 'mal_Mlym', 'GUJARATI': 'guj_Gujr', 'GURMUKHI': 'pan_Guru',
               'ORIYA': 'ory_Orya', 'OL CHIKI': 'sat_Olck', 'LATIN': 'eng_Latn'}
SHARED = {'DEVANAGARI': {'hin_Deva', 'mar_Deva', 'npi_Deva', 'san_Deva', 'gom_Deva',
                          'mai_Deva', 'brx_Deva', 'doi_Deva'},
          'BENGALI': {'ben_Beng', 'asm_Beng', 'mni_Beng'},
          'ARABIC': {'urd_Arab', 'snd_Arab', 'kas_Arab'}}

@dataclass
class Segment:
    text: str
    language: str | None
    reason: str | None = None


def script(char):
    if not unicodedata.category(char).startswith(('L', 'M')):
        return None
    name = unicodedata.name(char, '')
    for key in (*SCRIPT_LANG, *SHARED):
        if key in name:
            return key
    return 'UNKNOWN'


def language(text, kind, source, identify):
    if kind in SHARED:
        if source in SHARED[kind]:
            return source
        # Only strong lexical cues; shared scripts alone do not identify a language.
        if kind == 'DEVANAGARI':
            if re.search(r'(?<![\u0900-\u097f])(आम्ही|आणि|ठेव|सुरू|करू|तयार)(?![\u0900-\u097f])', text):
                return 'mar_Deva'
            if re.search(r'(?<![\u0900-\u097f])(है|हैं|को|करना|अगर|मिले|तुरंत)(?![\u0900-\u097f])', text):
                return 'hin_Deva'
        guess = identify(text)
        return guess if guess in SHARED[kind] else None
    if kind == 'LATIN' and source == 'auto' and len(text.split()) >= 3:
        guess = identify(text)
        if guess != 'eng_Latn':
            return None
    return SCRIPT_LANG.get(kind)


def plan(text, source, identify, terms=DEFAULT_TERMS, mixed=True, max_chars=350):
    """Exact source coverage, sentence boundaries, script runs, protected islands."""
    escaped = [re.escape(t) for t in sorted(set(terms), key=len, reverse=True) if t]
    protected = r'(?<!\w)(?:' + '|'.join(escaped) + r')(?!\w)' if escaped else r'(?!)'
    # Keep numeric facts in grammatical context; validate them after inference.
    # Version labels and code identifiers remain literal protected islands.
    protected += r'|\bv\d+(?:\.\d+)+\b|\b[A-Za-z]+(?:[_][A-Za-z0-9]+)+\b'
    parts, pos = [], 0
    for match in re.finditer(protected, text):
        parts.extend(_plain(text[pos:match.start()], source, identify, mixed, max_chars))
        parts.append(Segment(match.group(), None))
        pos = match.end()
    parts.extend(_plain(text[pos:], source, identify, mixed, max_chars))
    return parts


def _plain(text, source, identify, mixed, max_chars):
    result = []
    # Do not split decimal points or Node.js. All separators remain in source order.
    for sentence in re.split(r'([!?।॥\n]+|(?<!\w)\.(?=\s|$)|(?<=\w)\.(?=\s|$))', text):
        if not sentence:
            continue
        runs = []
        for char in sentence:
            kind = script(char)
            if kind is None:
                if runs:
                    runs[-1][1] += char
                else:
                    runs.append([None, char])
            elif runs and runs[-1][0] == kind:
                runs[-1][1] += char
            else:
                runs.append([kind, char])
        for kind, value in runs:
            lang = language(value, kind, source, identify) if mixed else (source if source != 'auto' else identify(value))
            if kind is None:
                result.append(Segment(value, None))
                continue
            reason = None if lang else 'Uncertain or unsupported source language; original retained.'
            # Bound model input without truncating source; prefer whitespace boundaries.
            while len(value) > max_chars:
                cut = value.rfind(' ', 0, max_chars + 1)
                cut = cut + 1 if cut > 0 else max_chars
                result.append(Segment(value[:cut], lang, reason))
                value = value[cut:]
            if value:
                result.append(Segment(value, lang, reason))
    return result


def translate_segments(text, source, target, identify, run, terms=DEFAULT_TERMS,
                       mixed=True, batch_size=8):
    # Request-local memoization only; never retain user text between requests.
    identified = {}
    def identify_once(value):
        if value not in identified:
            identified[value] = identify(value)
        return identified[value]
    segments = plan(text, source, identify_once, terms, mixed)
    outputs = [s.text for s in segments]
    warnings = []
    if len(set(s.language for s in segments if s.language)) > 1:
        warnings.append({'segment': 0, 'message': 'Mixed-language spans were translated separately; review grammar and meaning.'})
    groups = defaultdict(list)
    detected = list(dict.fromkeys(s.language for s in segments if s.language))
    for i, segment in enumerate(segments):
        if segment.reason:
            warnings.append({'segment': i, 'message': segment.reason})
        if segment.language and segment.language != target:
            groups[segment.language].append(i)
    models = []
    inference_batches = 0
    inference_segments = 0
    for lang, indexes in groups.items():
        # Infer repeated spans once, then restore every occurrence independently.
        occurrences = defaultdict(list)
        for i in indexes:
            occurrences[segments[i].text.strip()].append(i)
        indexes = [rows[0] for rows in occurrences.values()]
        for offset in range(0, len(indexes), batch_size):
            chunk = indexes[offset:offset + batch_size]
            originals = [segments[i].text for i in chunk]
            inference_batches += 1
            inference_segments += len(originals)
            translated, model = run([s.strip() for s in originals], lang, target)
            models.append(model)
            counts = Counter(s.strip() for s in translated if s and s.strip())
            source_counts = Counter(s.strip() for s in originals)
            for j, i in enumerate(chunk):
                value = translated[j].strip() if j < len(translated) and translated[j] else ''
                invalid = not value
                if value and counts[value] > 1 and len(source_counts) > 1:
                    invalid = True
                if invalid:
                    warnings.append({'segment': i, 'message': 'Empty, missing or duplicated output; original retained.'})
                    continue
                original = originals[j]
                # Sentence punctuation is already retained as its own source segment.
                if not re.search(r'[.!?।॥]$', original.rstrip()):
                    value = re.sub(r'[.!?।॥]+$', '', value).rstrip()
                    if not value:
                        warnings.append({'segment': i, 'message': 'Punctuation-only output; original retained.'})
                        continue
                leading = original[:len(original) - len(original.lstrip())]
                trailing = original[len(original.rstrip()):]
                for occurrence in occurrences[original.strip()]:
                    original_occurrence = segments[occurrence].text
                    leading = original_occurrence[:len(original_occurrence) - len(original_occurrence.lstrip())]
                    trailing = original_occurrence[len(original_occurrence.rstrip()):]
                    outputs[occurrence] = leading + value + trailing
    assembled = ''.join(outputs)
    for term in terms:
        if not term:
            continue
        pattern = r'(?<!\w)' + re.escape(term) + r'(?!\w)'
        if len(re.findall(pattern, assembled)) != len(re.findall(pattern, text)):
            assembled = text
            warnings.append({'segment': 0, 'message': 'Protected term validation failed; original input retained.'})
            break
    # Reject newly invented numeric facts, including numbers produced by a model.
    numeric = r'\d+(?:[.:/,-]\d+)*'
    if Counter(re.findall(numeric, assembled)) != Counter(re.findall(numeric, text)):
        assembled = text
        warnings.append({'segment': 0, 'message': 'Numeric preservation check failed; original input retained.'})
    return {'translated_text': assembled, 'detected_languages': detected,
            'warnings': warnings, 'model': ','.join(dict.fromkeys(models)) or 'none',
            'finish_reason': 'partial' if warnings else 'complete',
            'inference_batches': inference_batches, 'inference_segments': inference_segments}
