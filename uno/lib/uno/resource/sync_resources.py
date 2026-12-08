#!
# -*- coding: utf-8 -*-

"""
╔════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                    ║
║   Copyright (c) 2020-25 https://prrvchr.github.io                                  ║
║                                                                                    ║
║   Permission is hereby granted, free of charge, to any person obtaining            ║
║   a copy of this software and associated documentation files (the "Software"),     ║
║   to deal in the Software without restriction, including without limitation        ║
║   the rights to use, copy, modify, merge, publish, distribute, sublicense,         ║
║   and/or sell copies of the Software, and to permit persons to whom the Software   ║
║   is furnished to do so, subject to the following conditions:                      ║
║                                                                                    ║
║   The above copyright notice and this permission notice shall be included in       ║
║   all copies or substantial portions of the Software.                              ║
║                                                                                    ║
║   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,                  ║
║   EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES                  ║
║   OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.        ║
║   IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY             ║
║   CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,             ║
║   TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE       ║
║   OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                                    ║
║                                                                                    ║
╚════════════════════════════════════════════════════════════════════════════════════╝
"""

import re
from pathlib import Path

PROP_LINE = re.compile(r'^(\d+)\s*=\s*(.*)$')
STOP_WORDS = {'the', 'a', 'an', 'of', 'for', 'to', 'in', 'with', 'on', 'is', 'has', 'been'}

g_resource = 'resource'


def parse_properties(path):
    entries = {}
    for line in Path(path).read_text(encoding='latin-1').splitlines():
        m = PROP_LINE.match(line.strip())
        if m:
            entries[int(m.group(1))] = m.group(2).strip()
    return entries


def slugify(text, max_words=4):
    clean = re.sub(r'\{[^}]*\}', '', text)
    words = re.findall(r'[a-zA-Z0-9]+', clean)
    filtered = [w for w in words if w.lower() not in STOP_WORDS] or words
    return '_'.join(w.upper() for w in filtered[:max_words])


def build_enum_block(en_path, enum_name):
    en_entries = parse_properties(en_path)
    lines = [f'class {enum_name}(IntEnum):']
    used_names = set()
    current_class = ''
    current_method = ''

    for code in sorted(en_entries):
        value = en_entries[code]
        is_5digits = code >= 10000

        if is_5digits and code % 10000 == 0:
            current_class = value
            lines.append(f'    # === {current_class} ({code}) ===')
        elif (is_5digits and code % 100 == 0) or (not is_5digits and code % 10 == 0):
            current_method = slugify(value, max_words=6)
            label = f'{current_class}.{value}' if current_class else value
            lines.append(f'    # --- {label} ({code}) ---')
        else:
            prefix = f'{current_method}_' if current_method else ''
            msg_slug = slugify(value)
            base_name = f'{prefix}{msg_slug}' if msg_slug else f'{current_method}_MSG'
            if not base_name or base_name[0].isdigit():
                base_name = f'MSG_{base_name}'

            name = base_name
            suffix = 2
            while name in used_names:
                name = f'{base_name}_{suffix}'
                suffix += 1
            used_names.add(name)

            lines.append(f'    {name} = {code}  # {value}')

    if not used_names:
        lines.append('    pass')
    return lines


def sync_all_resources(pkg_dir, ref_locale='en_US'):
    # pkg_dir = .../source/<Extension>/service/pythonpath/<pkg>
    ext_path = pkg_dir.parents[2]
    res_path = ext_path / g_resource
    output_py = pkg_dir / 'messages.py'

    ref_files = sorted(res_path.glob(f'*_{ref_locale}.properties'))
    if not ref_files:
        print(f'[ERREUR] Aucun fichier *_{ref_locale}.properties trouvé dans {res_path}')
        return

    output_lines = [
        '# -*- coding: utf-8 -*-',
        f'# Fichier généré automatiquement depuis /{g_resource}/',
        '# Ne pas modifier manuellement.',
        '',
        'from enum import IntEnum',
    ]

    for en_file in ref_files:
        base_name = en_file.name.replace(f'_{ref_locale}.properties', '')
        enum_name = f'{base_name}Msg'

        en_entries = parse_properties(en_file)
        for lang_file in sorted(res_path.glob(f'{base_name}_*.properties')):
            if lang_file == en_file:
                continue
            lang_entries = parse_properties(lang_file)
            missing = sorted(en_entries.keys() - lang_entries.keys())
            extra = sorted(lang_entries.keys() - en_entries.keys())
            if missing:
                print(f'[ATTENTION] {lang_file.name} : clés manquantes {missing}')
            if extra:
                print(f'[ATTENTION] {lang_file.name} : clés en trop {extra}')
            for k in sorted(en_entries.keys() & lang_entries.keys()):
                if en_entries[k].count('{}') != lang_entries[k].count('{}'):
                    print(f'[ERREUR FORMAT] {lang_file.name} clé {k} : nombre de {{}} différent')

        enum_lines = build_enum_block(en_file, enum_name)
        output_lines.extend(['', ''] + enum_lines)
        print(f'[OK] {enum_name} généré depuis {en_file.name}')

    output_py.write_text('\n'.join(output_lines) + '\n', encoding='utf-8')
    print(f'[SUCCÈS] Fichier généré : {output_py}')


if __name__ == '__main__':
    # .absolute() conserve le chemin du lien symbolique dans l'extension (sans suivre vers le subrepo uno)
    link_dir = Path(__file__).absolute().parent
    sync_all_resources(link_dir)
