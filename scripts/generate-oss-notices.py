"""Generate reviewed notices from actual release artifacts, POMs and embedded NOTICEs.

Run :app:exportReleaseDependencies first. --check compares inventory only and
requires no network, making a stale list fail CI when dependencies change.
"""
import argparse
import gzip
from html import escape
import io
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET
import zipfile

from legal_documents import page

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'server/legal'
NS = {'m': 'http://maven.apache.org/POM/4.0.0'}
LICENSE_URLS = {
    'Apache-2.0': 'https://www.apache.org/licenses/LICENSE-2.0.txt',
    'MPL-2.0': 'https://raw.githubusercontent.com/spdx/license-list-data/main/text/MPL-2.0.txt',
}


def coordinate(row):
    return ':'.join(row[k] for k in ('group', 'name', 'version'))


def pom(group, name, version):
    import requests
    if not all(re.fullmatch(r'[A-Za-z0-9_.+-]+', part) and part not in ('.', '..') for part in (group, name, version)):
        raise ValueError('Invalid Maven coordinate')
    cache = Path.home() / '.gradle/caches/modules-2/files-2.1' / group / name / version
    files = list(cache.glob('*/*.pom'))
    repo = 'https://dl.google.com/dl/android/maven2' if group.startswith('androidx.') or group == 'com.google.android.material' else 'https://repo.maven.apache.org/maven2'
    url = f"{repo}/{group.replace('.', '/')}/{name}/{version}/{name}-{version}.pom"
    if files:
        data = files[0].read_bytes()
    else:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.content
    return ET.fromstring(data), url


def metadata(group, name, version, depth=0):
    if depth > 5:
        raise ValueError('Unexpected Maven parent chain')
    root, url = pom(group, name, version)
    licenses = root.findall('m:licenses/m:license', NS)
    if not licenses:
        parent = root.find('m:parent', NS)
        if parent is None:
            raise ValueError(f'License requires manual review: {group}:{name}:{version}')
        inherited = metadata(*(parent.findtext('m:' + k, namespaces=NS) for k in ('groupId', 'artifactId', 'version')), depth=depth+1)
        return {'pom_url': url, 'license_parent_pom_url': inherited['pom_url'], 'licenses': inherited['licenses']}
    for license in licenses:
        label = license.findtext('m:name', default='', namespaces=NS).lower()
        if 'apache' not in label or ('2.0' not in label and '2' not in label):
            raise ValueError(f'Unreviewed license {label}: {group}:{name}:{version}')
    return {'pom_url': url, 'licenses': ['Apache-2.0']}


def notices(artifact):
    result = []
    def scan(z, prefix=''):
        for name in z.namelist():
            if re.search(r'(?i)(?:^|/)(?:LICENSE|NOTICE|COPYRIGHT)(?:[._-]|$)', name) and not name.endswith('/'):
                result.append({'path': prefix + name, 'text': z.read(name).decode('utf-8')})
    with zipfile.ZipFile(artifact) as outer:
        scan(outer)
        if 'classes.jar' in outer.namelist():
            with zipfile.ZipFile(io.BytesIO(outer.read('classes.jar'))) as inner:
                scan(inner, 'classes.jar!/')
    return result


def suffix_source(artifact):
    """Expose editable rules from the exact bundled PSL, not a newer online list."""
    with zipfile.ZipFile(artifact) as z:
        data = gzip.decompress(z.read('okhttp3/internal/publicsuffix/publicsuffixes.gz'))
    length = struct.unpack('>I', data[:4])[0]
    rules = data[4:4+length]
    offset = 4 + length
    exception_length = struct.unpack('>I', data[offset:offset+4])[0]
    exceptions = data[offset+4:offset+4+exception_length]
    if offset + 4 + exception_length != len(data):
        raise ValueError('Unknown PSL format')
    text = ('// Public Suffix List rules from the unmodified OkHttp 4.12.0 resource.\n'
            '// This Source Code Form is subject to the Mozilla Public License, v. 2.0.\n'
            '// https://mozilla.org/MPL/2.0/ ; upstream: https://publicsuffix.org/list/\n'
            '// Binary framing was removed and exception ! prefixes restored for editing.\n')
    return text + rules.decode('utf-8') + ''.join('!' + line + '\n' for line in exceptions.decode('utf-8').splitlines())


def render(data):
    body = f'<p>Android release 앱에 포함된 직접·간접 라이브러리 {len(data["components"])}개와 부속 데이터의 고지입니다. 원래 저작권과 라이선스는 각 권리자에게 있습니다.</p>'
    for row in data['components']:
        body += f'<details><summary>{escape(row["coordinate"])}</summary><p>라이선스: {escape(", ".join(row["licenses"]))}</p><p><a href="{escape(row["pom_url"], quote=True)}" rel="noopener noreferrer">배포 메타데이터 원문</a></p>'
        for notice in row['notices']:
            body += f'<h3>{escape(notice["path"])}</h3><pre>{escape(notice["text"])}</pre>'
        body += '</details>'
    body += '<h2>Public Suffix List 데이터</h2><p>OkHttp에 포함된 공개 도메인 접미사 목록은 MPL 2.0을 따릅니다. 원본 NOTICE를 위 OkHttp 항목에 보존했습니다. 아래에는 이 앱에 들어 있는 목록과 동일한 규칙을 사람이 편집할 수 있는 텍스트로 포함합니다.</p><p><a href="https://publicsuffix.org/list/" rel="noopener noreferrer">프로젝트 및 원본 소스</a></p>'
    source = (FOLDER / 'third-party/public-suffix-list.txt').read_text(encoding='utf-8')
    body += '<details><summary>이 앱에 포함된 도메인 목록 소스 보기 · MPL 2.0</summary><pre>' + escape(source) + '</pre></details>'
    for name in ('Apache-2.0', 'MPL-2.0'):
        text = (FOLDER / f'license-texts/{name}.txt').read_text(encoding='utf-8')
        body += f'<details><summary>{name} 라이선스 전문</summary><pre>{escape(text)}</pre></details>'
    return page('오픈소스 라이선스', body)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--inventory', type=Path, default=ROOT / 'app/build/reports/open-source/release-dependencies.json')
    args = parser.parse_args()
    rows = json.loads(args.inventory.read_text(encoding='utf-8'))
    output = FOLDER / 'licenses.json'
    if args.check:
        data = json.loads(output.read_text(encoding='utf-8'))
        if sorted(set(coordinate(r) for r in rows)) != sorted(r['coordinate'] for r in data['components']):
            raise SystemExit('Release dependencies changed: regenerate and review OSS notices')
        if (FOLDER / 'licenses.html').read_text(encoding='utf-8') != render(data):
            raise SystemExit('OSS notice HTML is stale')
        print(f'OSS notices verified: {len(data["components"])} release components plus MPL dataset')
    else:
        import requests
        (FOLDER / 'license-texts').mkdir(parents=True, exist_ok=True)
        for name, url in LICENSE_URLS.items():
            if (FOLDER / f'license-texts/{name}.txt').is_file():
                continue
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            if 'text/html' in response.headers.get('Content-Type', ''):
                raise ValueError('Expected plain license text')
            (FOLDER / f'license-texts/{name}.txt').write_text(response.content.decode('utf-8'), encoding='utf-8')
        components = {}
        for row in rows:
            key = coordinate(row)
            if key not in components:
                components[key] = {'coordinate': key, **metadata(row['group'], row['name'], row['version']), 'notices': []}
            for notice in notices(row['file']):
                if notice not in components[key]['notices']:
                    components[key]['notices'].append(notice)
        okhttp = next(r for r in rows if r['group'] == 'com.squareup.okhttp3' and r['name'] == 'okhttp')
        (FOLDER / 'third-party').mkdir(exist_ok=True)
        (FOLDER / 'third-party/public-suffix-list.txt').write_text(suffix_source(okhttp['file']), encoding='utf-8')
        data = {'components': list(components.values()), 'license_text_sources': LICENSE_URLS, 'supplemental_license': 'MPL-2.0'}
        output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (FOLDER / 'licenses.html').write_text(render(data), encoding='utf-8')
        print(f'OSS notices generated: {len(components)} release components plus MPL dataset')
