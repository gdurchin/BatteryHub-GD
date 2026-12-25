"""Read-only release inventory. Any API, git or metadata error fails detection."""
import json
import os
from pathlib import Path
import re
import subprocess

UPSTREAM = 'krisgfx9/Wireless-Device-Battery-Monitor'
FORK = 'gdurchin/BatteryHub-GD'


def run(*args):
    return subprocess.check_output(args, text=True, encoding='utf-8', timeout=90).strip()


def release(repo):
    data = json.loads(run('gh', 'api', f'repos/{repo}/releases/latest'))
    if data['draft'] is not False or data['prerelease'] is not False or not data['published_at']:
        raise ValueError('Not a published stable release')
    if not re.fullmatch(r'v\d+\.\d+\.\d+', data['tag_name']):
        raise ValueError('Invalid stable tag')
    return data


def numbers(tag):
    return tuple(map(int, tag[1:].split('.')))


def inspect(revision):
    if not re.fullmatch('[1-9][0-9]?', revision):
        raise ValueError('Invalid GD revision')
    upstream = release(UPSTREAM)
    tag = upstream['tag_name']
    major, minor, patch = numbers(tag)
    target = (major, minor, patch * 100 + int(revision))
    if max(target) > 65535:
        raise ValueError('Windows version overflow')
    version = '.'.join(map(str, target))
    url = f'https://github.com/{UPSTREAM}.git'
    run('git', 'fetch', '--no-tags', url, 'refs/heads/main:refs/remotes/upstream/main')
    run('git', 'fetch', '--no-tags', url, 'refs/tags/' + tag)
    commit = run('git', 'rev-parse', 'FETCH_HEAD^{commit}')
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Invalid commit')
    run('git', 'merge-base', '--is-ancestor', commit, 'refs/remotes/upstream/main')
    print(f"{tag} published {upstream['published_at']} commit {commit}, patch {patch} x 100 + {revision} => v{version}", flush=True)
    latest = release(FORK)['tag_name']
    ref = 'refs/tags/v' + version
    exists = bool(run('git', 'ls-remote', '--refs', 'origin', ref))
    print(f'Latest GD {latest}, target tag exists={exists}', flush=True)
    if exists:
        own = json.loads(run('gh', 'api', f'repos/{FORK}/releases/tags/v{version}'))
        if (own['tag_name'] != 'v' + version or own['draft'] or own['prerelease']
                or not own['published_at'] or numbers(latest) < target):
            raise ValueError('Incomplete GD release')
        run('git', 'merge-base', '--is-ancestor', commit, ref + '^{commit}')
        run('git', 'merge-base', '--is-ancestor', ref + '^{commit}', 'HEAD')
    elif numbers(latest) >= target:
        raise ValueError('Missing GD tag or version regression')
    return dict(version=version, upstream=tag, target=commit, needed=str(not exists).lower())


if __name__ == '__main__':
    if os.environ['GITHUB_REPOSITORY'] != FORK:
        raise SystemExit('Wrong fork')
    values = inspect(Path('GD_REVISION').read_text().strip())
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
        for key, value in values.items():
            print(f'{key}={value}', file=out)
