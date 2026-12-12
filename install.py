"""Install Hyper Neuralese for new sessions and as a named command or skill."""
import argparse
import os
from pathlib import Path
import stat
import tempfile

NAME = 'hyper-neuralese'
SOURCE = Path(__file__).resolve().parent / 'skills' / NAME
SKILL = (SOURCE / 'SKILL.md').read_bytes()
PROMPT = SKILL.decode().split('---', 2)[2].strip()
START = '<!-- hyper-neuralese -->'
END = '<!-- /hyper-neuralese -->'
HOSTS = ('freehand', 'codex', 'claude', 'gemini', 'opencode', 'custom')


def profile(host):
    home = Path.home()
    roots = {
        'freehand': os.getenv('FREEHAND_HOME') or home / '.freehand',
        'codex': os.getenv('CODEX_HOME') or home / '.codex',
        'claude': os.getenv('CLAUDE_CONFIG_DIR') or home / '.claude',
        'gemini': home / '.gemini',
        'opencode': Path(os.getenv('XDG_CONFIG_HOME') or home / '.config') / 'opencode',
    }
    root = Path(roots[host]).expanduser()
    filename = {'claude': 'CLAUDE.md', 'gemini': 'GEMINI.md'}.get(host, 'AGENTS.md')
    override = root / 'AGENTS.override.md'
    if host == 'codex' and override.is_file() and override.read_bytes().strip():
        filename = override.name
    return root / filename, root / 'skills'


def read(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SystemExit(f'Refusing non-regular file: {path}')
    return path.read_bytes() if path.exists() else None


def startup(data, remove):
    # Keep all bytes outside our block, including the original final newline.
    text = (data or b'').decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    block = nl.join([START, PROMPT, END, ''])
    if START in text or END in text:
        if text.count(START) != 1 or text.count(END) != 1 or block not in text:
            raise SystemExit('Edited or duplicate Hyper Neuralese block; review it manually.')
        if not remove:
            return data
        before, after = text.split(block)
        return (before.removesuffix(nl * 2) + after).encode('utf-8')
    if remove:
        return data
    return (text + (nl * 2 if text else '') + block).encode('utf-8')


def replace(path, original, content):
    if content is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if original is None:
        with path.open('xb') as stream:
            stream.write(content)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_bytes(content)
        temp.chmod(stat.S_IMODE(path.stat().st_mode))
        if read(path) != original:
            raise SystemExit(f'File changed during installation: {path}')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def install(host, *, instructions=None, skills_dir=None, skill_only=False,
            default_only=False, remove=False, dry_run=False, status=False):
    if host == 'custom':
        if not instructions and not skills_dir:
            raise SystemExit('custom requires --instructions FILE and/or --skills-dir DIR')
        if (skill_only and not skills_dir) or (default_only and not instructions):
            raise SystemExit('Provide a path for the selected mode.')
    elif instructions or skills_dir:
        raise SystemExit('Use custom to specify paths.')
    else:
        instructions, skills_dir = profile(host)

    targets = {}
    if instructions and not skill_only:
        targets[Path(instructions).expanduser()] = None
    if skills_dir and not default_only:
        root = Path(skills_dir).expanduser() / NAME
        if host == 'freehand':
            skill = root.parent.parent / 'commands' / f'{NAME}.md'
        else:
            skill = root / 'SKILL.md'
        if any(p.resolve() == skill.resolve() for p in targets):
            raise SystemExit('Instructions and skill must be separate files.')
        targets[skill] = SKILL
        if host == 'codex':
            targets[root / 'agents/openai.yaml'] = (SOURCE / 'agents/openai.yaml').read_bytes()

    changes = []
    for path, payload in targets.items():
        old = read(path)
        if payload is None:
            new = startup(old, remove)
            present = START.encode() in (old or b'')
        else:
            if old not in (None, payload):
                raise SystemExit(f'Conflicting file: {path}. Back it up and move it first.')
            new = None if remove else payload
            present = old is not None
        if status:
            print('Installed:' if present else 'Missing:', path)
        if new != old:
            changes.append((path, old, new))
    if status:
        return not changes
    for path, old, new in changes:
        action = 'Remove from' if remove else 'Install in'
        print('Would ' + action.lower() if dry_run else action, path)
        if not dry_run:
            replace(path, old, new)
    if not changes:
        print('No changes needed.')
    return True


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('host', choices=HOSTS)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--skill-only', action='store_true', help='only the named skill or command')
    mode.add_argument('--default-only', action='store_true', help='only the startup instructions')
    action = cli.add_mutually_exclusive_group()
    action.add_argument('--remove', action='store_true', help='uninstall the selected components')
    action.add_argument('--status', action='store_true', help='exit 1 if a component is missing')
    cli.add_argument('--dry-run', action='store_true', help='preview without writing files')
    cli.add_argument('--instructions', metavar='FILE', help='custom: UTF-8 Markdown instructions')
    cli.add_argument('--skills-dir', metavar='DIR', help='custom: parent directory for SKILL.md skills')
    try:
        if not install(**vars(cli.parse_args())):
            raise SystemExit(1)
    except (OSError, UnicodeError) as exc:
        cli.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
