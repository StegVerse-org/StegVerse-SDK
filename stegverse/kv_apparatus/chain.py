import hashlib, json, os, threading

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

class Chain:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.entries = []
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line: self.entries.append(json.loads(line))
    def _disk_entries(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path) as f:
            return [json.loads(line) for line in f if line.strip()]
    def _sync(self):
        # Adopt the file's entries when they strictly extend ours with a
        # matching prefix (another process appended since we loaded).
        # Returns False when the file and memory disagree in the overlap:
        # an existing fork, which no append may deepen.
        disk = self._disk_entries()
        if len(disk) >= len(self.entries) and \
           [e['hash'] for e in disk[:len(self.entries)]] == \
           [e['hash'] for e in self.entries]:
            self.entries = disk
            return True
        return False
    def append(self, entry):
        with self.lock:
            if not self._sync():
                raise RuntimeError(
                    'chain file diverged from memory; refusing to append')
            e = dict(entry)
            e['seq'] = len(self.entries) + 1
            e['prev_hash'] = self.entries[-1]['hash'] if self.entries else 'GENESIS'
            e['hash'] = hashlib.sha256(canon({k: v for k, v in e.items() if k != 'hash'})).hexdigest()
            with open(self.path, 'a') as f: f.write(json.dumps(e, sort_keys=True) + '\n')
            self.entries.append(e)
            return e
    def replay(self):
        # The file is the record: when memory and the file disagree, the
        # verdict is computed over the file's entries, never the cache.
        if self._sync():
            entries = self.entries
        else:
            entries = self._disk_entries()
        prev = 'GENESIS'
        for i, e in enumerate(entries, 1):
            if e['seq'] != i or e['prev_hash'] != prev: return {'verdict': 'DIVERGED', 'at': i}
            h = hashlib.sha256(canon({k: v for k, v in e.items() if k != 'hash'})).hexdigest()
            if h != e['hash']: return {'verdict': 'DIVERGED', 'at': i}
            prev = e['hash']
        return {'verdict': 'MATCH', 'entries': len(entries),
                'terminal_anchor': entries[-1]['hash'] if entries else None}
