#!/usr/bin/env python3
"""5000词筛选台局域网服务：页面 + 服务端标记存储（手机/电脑共用一份进度）。"""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(BASE, 'web')
DATA = os.path.join(BASE, 'data')
HTML = os.path.join(WEB, 'index.html')
PASS = os.path.join(WEB, 'pass.html')
HARD_HTML = os.path.join(WEB, 'hard.html')
WORDLIST = os.path.join(DATA, 'wordlist_5000.csv')
MARKS = os.path.join(DATA, 'marks.json')
HARD = os.path.join(DATA, 'hard.json')
LOCK = threading.Lock()
PORT = 8642


def build_passwords():
    """生词 = 5000 词表里所有没标'认识'的词，按 rank 排序，均分三份。"""
    import csv
    marks = read_marks()
    vocab = []
    with open(WORDLIST, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if marks.get(row['word']) == 1:
                continue
            vocab.append([int(row['rank']), row['word'], row['pos'], row['zh']])
    vocab.sort(key=lambda r: r[0])
    n = len(vocab)
    third = (n + 2) // 3
    return {'lists': [vocab[0:third], vocab[third:third * 2], vocab[third * 2:]]}


def read_marks():
    try:
        with open(MARKS, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def read_hard():
    """难词表: {word: added_ts}"""
    try:
        with open(HARD, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def write_hard(data):
    tmp = HARD + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True)
    os.replace(tmp, HARD)


def hard_rows():
    """难词表联词表, 输出 [rank, word, pos, zh, added_ts], 按加入时间倒序。"""
    import csv
    hard = read_hard()
    info = {}
    with open(WORDLIST, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['word'] in hard:
                info[row['word']] = [int(row['rank']), row['word'], row['pos'], row['zh']]
    rows = [info[w] + [ts] for w, ts in hard.items() if w in info]
    rows.sort(key=lambda r: r[4], reverse=True)
    return rows


def write_marks(data):
    tmp = MARKS + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, MARKS)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/' or self.path.startswith('/index'):
            try:
                with open(HTML, 'rb') as f:
                    self._send(200, f.read(), 'text/html')
            except Exception as e:
                self._send(500, str(e).encode())
        elif self.path.startswith('/pass'):
            try:
                with open(PASS, 'rb') as f:
                    self._send(200, f.read(), 'text/html')
            except Exception as e:
                self._send(500, str(e).encode())
        elif self.path.startswith('/hard'):
            try:
                with open(HARD_HTML, 'rb') as f:
                    self._send(200, f.read(), 'text/html')
            except Exception as e:
                self._send(500, str(e).encode())
        elif self.path == '/api/hard-data':
            try:
                with LOCK:
                    body = json.dumps(hard_rows()).encode()
                self._send(200, body)
            except Exception as e:
                self._send(500, str(e).encode())
        elif self.path == '/api/passwords':
            try:
                body = json.dumps(build_passwords()).encode()
                self._send(200, body)
            except Exception as e:
                self._send(500, str(e).encode())
        elif self.path == '/api/marks':
            with LOCK:
                self._send(200, json.dumps(read_marks()).encode())
        else:
            self._send(404, b'not found')

    def do_POST(self):
        if self.path == '/api/hard':
            n = int(self.headers.get('Content-Length', 0))
            try:
                req = json.loads(self.rfile.read(n).decode('utf-8'))
                word = str(req.get('word', '')).strip()
                op = req.get('op')
                assert word and op in ('add', 'remove')
            except Exception:
                self._send(400, b'bad json')
                return
            with LOCK:
                hard = read_hard()
                if op == 'add':
                    import time
                    hard[word] = int(time.time())
                else:
                    hard.pop(word, None)
                write_hard(hard)
                self._send(200, json.dumps({'word': word, 'in_hard': op == 'add',
                                            'count': len(hard)}).encode())
            return
        if self.path != '/api/marks':
            self._send(404, b'not found')
            return
        n = int(self.headers.get('Content-Length', 0))
        try:
            incoming = json.loads(self.rfile.read(n).decode('utf-8'))
            assert isinstance(incoming, dict)
        except Exception:
            self._send(400, b'bad json')
            return
        with LOCK:
            merged = read_marks()
            for k, v in incoming.items():
                if v in (1, 2, 3):
                    merged[k] = v
            write_marks(merged)
            self._send(200, json.dumps(merged).encode())


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('0.0.0.0', PORT), Handler)
    print(f'vocab server on 0.0.0.0:{PORT}, marks file: {MARKS}')
    srv.serve_forever()
