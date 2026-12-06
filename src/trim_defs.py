#!/usr/bin/env python3
# 精简词表释义: 按 pos 列词性频率排序释义组, 常用义在前, 删专业义, 每组最多4条
import csv, re, sys

# pos 频率代码 -> zh 释义组的词性前缀
CODE2PREFIX = {
    'v': {'v', 'vt', 'vi', 'aux', 'vbl'},
    'n': {'n', 'npl'},
    'j': {'a', 'adj'},
    'r': {'ad', 'adv'},
    'i': {'prep'},
    'c': {'conj'},
    'p': {'pron'},
    'd': {'a', 'adj', 'pron'},
    'a': {'art'},
    't': {'art'},
    'u': {'int', 'interj'},
    's': {'num'},
    'x': {'int', 'interj'},
}
JUNK = re.compile(r'\[(计|医|法|化|数|经|建|机|电|体|海|天|军|农|植|动|解|地|光|声|核|统|军)\]|计算机|专业术语')
MARKER = re.compile(r'(?:^|；|;)\s*([a-z]{1,5})\.\s*')

def parse_pos(pos):
    out = {}
    for part in (pos or '').split('/'):
        if ':' in part:
            k, v = part.split(':', 1)
            try:
                out[k.strip()] = float(v)
            except ValueError:
                pass
    return out

def split_groups(zh):
    """返回 [(prefix或None, 文本)]"""
    zh = zh.replace('\r', ' ').replace('\n', ' ').replace('\\r', ' ').replace('\\n', ' ')
    marks = list(MARKER.finditer(zh))
    groups = []
    if not marks:
        return [(None, zh)]
    if marks[0].start() > 0:
        head = zh[:marks[0].start()].strip('；; ')
        if head:
            groups.append((None, head))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(zh)
        groups.append((m.group(1), zh[m.end():end].strip('；; ')))
    return [(p, txt) for p, txt in groups if not (p and HEAD_JUNK.match(txt))]

def group_freq(prefix, freq):
    if prefix is None:
        return -1.0
    best = 0.0
    for code, prefixes in CODE2PREFIX.items():
        if prefix in prefixes:
            best = max(best, freq.get(code, 0.0))
    return best

HEAD_JUNK = re.compile(r'^\[(计|医|法|化|数|经|建|机|电|体|海|天|军|农|植|动|解|地|光|声|核|统)\]')

def clean_defs(text, keep=4):
    parts = [p.strip() for p in re.split(r'[,，;；]', text) if p.strip()]
    out = []
    for p in parts:
        if JUNK.search(p):
            break  # 从这里开始是专业义, 整段丢掉
        out.append(p)
    return out[:keep]

def trim(zh, pos):
    freq = parse_pos(pos)
    groups = []
    for prefix, text in split_groups(zh):
        defs = clean_defs(text)
        if defs:
            groups.append((group_freq(prefix, freq), prefix, defs))
    # 稳定排序: 频率降序
    groups.sort(key=lambda g: -g[0])
    # 固定保留排序后的前两组: 常用词性义在前, 次常用词性义在后
    kept = groups[:2]
    out = []
    for _, prefix, defs in kept:
        body = ', '.join(defs)
        out.append(f'{prefix}. {body}' if prefix else body)
    return '；'.join(out)

def process(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        rows = list(reader)
    header, body = rows[0], rows[1:]
    zh_i, pos_i = header.index('zh'), header.index('pos')
    for r in body:
        if len(r) > max(zh_i, pos_i):
            r[zh_i] = trim(r[zh_i], r[pos_i])
    with open(path, 'w', encoding='utf-8', newline='\r\n') as f:  # 不能带 BOM: vocab_server.py 用 utf-8 读, BOM 会毁掉表头
        csv.writer(f).writerows([header] + body)
    print(f'{path}: {len(body)} 行已处理')

if __name__ == '__main__':
    for p in sys.argv[1:]:
        process(p)
