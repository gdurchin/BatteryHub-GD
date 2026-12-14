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
        if k in result and v != result[k]:
            raise ValueError('Duplicate translation: ' + k)
        result[k] = v
    return result

template, zh = phrases('_template'), phrases('zh-CN')
keys = set(template)
for path in Path('src').glob('*.cpp'):
    keys.update(re.findall(r'\bTF?\(L"([^"\\]+)"[,)]', read(path)))
keys.update(re.findall(r'\{ L"[^"]+", L"([^"]+)", L"[^"]+", (?:true|false) \}', read('src/hotkey_model.h')))
tokens = lambda s: sorted(re.findall(r'\{[^}]+\}', s))
bad = sorted(k for k in keys if not zh.get(k) or tokens(k) != tokens(zh[k]) or not re.search('[一-龥]',zh[k]))
if bad:
    raise SystemExit('Chinese translation required: ' + str(bad))
for path, pattern in [('rapoo.cpp','0x4664, 0x1464'),('rapoo_protocol.h','0x4664'),('xinput.cpp','0x201B')]:
    if pattern not in read('src/drivers/' + path):
        raise SystemExit('GD device mapping missing: ' + path)
print(len(template), 'template keys;',len(zh),'Chinese strings')
