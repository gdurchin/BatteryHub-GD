"""Validate GD additions before building a Windows release."""
from pathlib import Path
import re

def read(path):
    return Path(path).read_text(encoding='utf-8-sig')

def phrases(name):
    result = {}
    for line in read('lang/' + name + '.txt').splitlines():
        if '=' not in line or line.lstrip().startswith(('#', '@')):
            continue
        k, v = map(str.strip, line.split('=', 1))
        if k in result and (name == "zh-CN" or v != result[k]):
            raise ValueError('Duplicate translation: ' + k)
        result[k] = v
    return result

template, zh = phrases('_template'), phrases('zh-CN')
keys = set(template)
for path in Path('src').glob('*.cpp'):
    keys.update(re.findall(r'\bTF?\(L"([^"\\]+)"[,)]', read(path)))
keys.update(re.findall(r'\{ L"[^"]+", L"([^"]+)", L"[^"]+", (?:true|false) \}', read('src/hotkey_model.h')))
for path in Path('src').rglob('*'):
    if path.suffix in ('.cpp', '.h'):
        keys.update(k.replace(r'\"', '"') for k in re.findall(r'\bTF?\(L"((?:\\.|[^"\\])+)"[,)]', read(path)))
for k, v in zh.items():
    if not k or not v or '\ufffd' in v or k.count(r'\n') != v.count(r'\n'):
        raise ValueError('Malformed translation: ' + k)
    if sorted(re.findall(r'\{[^}]+\}', k)) != sorted(re.findall(r'\{[^}]+\}', v)):
        raise ValueError('Placeholder mismatch: ' + k)
if zh.get('Screenshot of part of the screen') != '区域截图':
    raise ValueError('Localized screenshot entry missing')
for path, required in {
    'src/shortcuts_dialog.cpp': ['Search(TextOf(search_), T)', 'T(s->what)', 'T(s->where)'],
    'src/main.cpp': ['POLL_SECONDS[] = { 30,', 'updates::Repository', 'kReleasesPage.c_str()'],
    'src/drivers/rapoo.cpp': ['0x189F', 'Rapoo VT3S V2', 'Rapoo VT9'],
    'src/drivers/xinput.cpp': ['0x310A', 'ValidUltimateCapacity', 'ctx.IsClaimed', 'padStatus.levelText'],
    'src/update_win.cpp': ['GDUpdates', 'VerifyReleaseSignature(', 'SignedHash(', 'Repository + "/releases/latest"'],
    'src/update_apply.cpp': ['GDUpdates'],
    'tests/update_win_test.cpp': ['httpTest::path == L"/repos/gdurchin/BatteryHub-GD/releases/latest"'],
    'Makefile': ['-DGD_REPOSITORY=', '$(GD_FLAGS)', 'tests/xinput_gd_test.cpp'],
}.items():
    if any(x not in read(path) for x in required):
        raise ValueError('GD regression: ' + path)
if {p.name for p in Path('.github/workflows').glob('*.y*ml')} != {'gd.yml'}:
    raise ValueError('Review additional workflows')
tokens = lambda s: sorted(re.findall(r'\{[^}]+\}', s))
bad = sorted(k for k in keys if not zh.get(k) or tokens(k) != tokens(zh[k]) or not re.search('[一-龥]',zh[k]))
if bad:
    raise SystemExit('Chinese translation required: ' + str(bad))
for path, pattern in [('rapoo.cpp','0x4664, 0x1464'),('rapoo_protocol.h','0x4664'),('xinput.cpp','0x201B')]:
    if pattern not in read('src/drivers/' + path):
        raise SystemExit('GD device mapping missing: ' + path)
print(len(template), 'template keys;',len(zh),'Chinese strings')
