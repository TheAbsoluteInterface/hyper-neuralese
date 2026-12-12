"""Install one opt-in command or skill. Never overwrite a modified file."""
import argparse
import os
from pathlib import Path

NAME = 'hyper-neuralese'
SOURCE = Path(__file__).resolve().parent / 'skills' / NAME


def destinations(host):
    if host == 'freehand':
        home = Path(os.getenv('FREEHAND_HOME') or Path.home() / '.freehand')
        return {'SKILL.md': home / 'commands' / f'{NAME}.md'}
    home = Path(os.getenv('CODEX_HOME') or Path.home() / '.codex')
    root = home / 'skills' / NAME
    return {name: root / name for name in ('SKILL.md', 'agents/openai.yaml')}


def install(host):
    pending = {}
    for name, path in destinations(host).items():
        data = (SOURCE / name).read_bytes()
        if path.is_symlink() or (path.exists() and
                                 (not path.is_file() or path.read_bytes() != data)):
            raise SystemExit(f'Refusing to overwrite {path}. Back it up and move it first.')
        if not path.exists():
            pending[path] = data
    for path, data in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as file:
            file.write(data)
        print(f'Installed {path}')
    if not pending:
        print('Already installed.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('host', choices=('freehand', 'codex'))
    install(cli.parse_args().host)
