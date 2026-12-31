"""Check lesson/file equality and structure and optionally execute examples."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='execute selected Python and JavaScript examples')
    parser.add_argument('--prefix', default='', help='unit prefix, for example 5.4 or 5.4.1')
    args = parser.parse_args()
    readme = (ROOT/'README.md').read_text()
    sections = ('5.3', '5.4', '5.5', '5.6', '5.7', '5.10', '5.11', '5.12',
                '6.1', '6.2', '6.3', '6.4', '6.5', '6.6', '6.7', '6.8', '6.9',
                '6.10', '6.11', '8.1', '8.2', '8.3', '8.4', '8.5', '8.6', '8.7', '8.9', '8.10',
                '8.11', '8.12', '8.13', '8.14', '8.15', '9.1', '9.2', '9.3', '9.4', '9.5', '9.6',
                '9.7', '9.8', '10.1', '10.2', '10.3', '10.4',
                '11.1', '11.2', '11.3', '11.4', '11.5', '11.6', '11.7', '11.8', '11.9', '11.10',
                '12.1', '12.2', '12.3', '13.1', '13.2', '13.3', '13.4', '13.5',
                '14.1', '14.2', '14.3', '14.4', '14.5', '14.6', '14.7',
                '15.1', '15.2', '15.3', '15.4', '15.5', '15.6',
                '16.1', '16.2', '16.3', '16.4', '16.5', '16.6', '16.7',
                '17.1', '17.2', '17.3')
    pages = [p for section in sections
             for p in ROOT.glob(f'QA-{section}.*.md')]
    pages.sort(key=lambda p: tuple(map(int, p.name.split('-')[1].split('.'))))
    pages = [p for p in pages if not args.prefix or p.name.split('-')[1] == args.prefix
             or p.name.split('-')[1].startswith(args.prefix+'.')]
    if not pages:
        raise SystemExit('No matching lesson pages')
    examples = 0
    runners = {'python': [sys.executable, '-B'], 'javascript': ['node']}
    for page in pages:
        unit = page.name.split('-')[1]
        text = page.read_text()
        assert text.count('## Sources') == 1, page.name
        assert re.search(r'Verified on: \d{4}-\d{2}-\d{2}\s*$', text), page.name
        assert len(re.findall(r'^```', text, re.M)) % 2 == 0, page.name
        headings = re.findall(r'^## (.+)', text, re.M)
        assert headings[-1] == 'Sources', page.name
        for i, heading in enumerate(headings[:-1], 1):
            assert heading.startswith(f'{unit}.{i} '), (page.name, heading)
        for block in re.findall(r'```text\n(.*?)```', text, re.S):
            for line in block.splitlines():
                assert line.isascii() and len(line) < 65, (page.name, line)
        anchor = 'topic-'+unit.replace('.', '-')
        title = re.search(r'^# '+re.escape(unit)+r' (.+)$', text, re.M)[1]
        assert f'[{title}]({page.name}#{anchor})' in readme, page.name
        for destination in re.findall(r'\]\(([^)]+)\)', text):
            if destination.startswith(('http://', 'https://')):
                continue
            filename, _, fragment = destination.partition('#')
            target = ROOT/filename if filename else page
            assert target.exists(), (page.name, destination)
            if fragment:
                assert f'id="{fragment}"' in target.read_text(), (page.name, destination)
        for language, name, source in re.findall(
                r'```(python|javascript|yaml|sql) file=([^\n]+)\n(.*?)```', text, re.S):
            saved = ROOT/'code'/unit/name
            assert saved.read_text() == source, (page.name, 'inline/file mismatch', name)
            assert f'](code/{unit}/{name})' in text, (page.name, 'missing runnable link')
            examples += 1
            if language == 'python':
                compile(source, str(saved), 'exec')
            runner = runners.get(language)
            if args.run and runner:
                result = subprocess.run([*runner, str(saved)], cwd=ROOT,
                                        capture_output=True, text=True, timeout=60)
                assert result.returncode == 0, (name, result.stdout, result.stderr)
                print('PASS', unit, name, result.stdout.strip(), flush=True)
    print(f'{len(pages)} pages; {examples} matching example files; structure checks passed.')


if __name__ == '__main__':
    main()
