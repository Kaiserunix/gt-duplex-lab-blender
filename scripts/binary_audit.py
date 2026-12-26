"""Fail-closed, path-redacted checks of saved files. No Blender dependency."""
import gzip
import hashlib
import io
import os
from pathlib import Path
import re
import struct
import subprocess
import zlib

PNG = b'\x89PNG\r\n\x1a\n'
TEXT = {b'tEXt', b'zTXt', b'iTXt'}
DRIVE = re.compile(rb'[A-Za-z]:[\\/]')


def decode_blend(data):
    if data.startswith(b'\x28\xb5\x2f\xfd'):
        try:
            import zstandard
        except ImportError:  # isolated Python -S
            code = "process.stdout.write(require('node:zlib').zstdDecompressSync(require('node:fs').readFileSync(0)))"
            data = subprocess.run(['node', '-e', code], input=data, stdout=subprocess.PIPE, check=True).stdout
        else:
            with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(data), read_across_frames=True) as stream:
                data = stream.read()
        fmt = 'zstd'
    elif data.startswith(b'\x1f\x8b'):
        data, fmt = gzip.decompress(data), 'gzip'
    else:
        fmt = 'raw'
    if not data.startswith(b'BLENDER-v') or data[-24:-20] != b'ENDB':
        raise ValueError('invalid or incomplete 64-bit LE blend')
    return fmt, data


def ui_fields(data):
    """Resolve the UI directory from the file's own BHeads and SDNA, never a fixed file offset."""
    blocks = []
    p = 12
    while p < len(data):
        code, size, _, index, count = struct.unpack_from('<4sIQII', data, p)
        p += 24
        if code == b'DNA1':
            dna = data[p:p + size]
        elif code == b'DATA':
            blocks.append((index, p, size, count))
        p += size
    if p != len(data) or dna[:8] != b'SDNANAME':
        raise ValueError('invalid BHeads or DNA')
    def strings(pos):
        n, = struct.unpack_from('<I', dna, pos)
        pos += 4
        items = []
        for _ in range(n):
            end = dna.index(0, pos)
            items.append(dna[pos:end])
            pos = end + 1
        return items, (pos + 3) & ~3
    names, p = strings(8)
    types, p = strings(p + 4)
    lengths = struct.unpack_from('<%dH' % len(types), dna, p + 4)
    p = (p + 4 + 2 * len(types) + 3) & ~3
    if dna[p:p + 4] != b'STRC':
        raise ValueError('invalid SDNA')
    count, = struct.unpack_from('<I', dna, p + 4)
    p += 8
    targets = {}
    for idx in range(count):
        ti, nf = struct.unpack_from('<HH', dna, p)
        p += 4
        if types[ti] in (b'FileSelectParams', b'FileAssetSelectParams'):
            fields = [(types[t], names[n]) for t, n in struct.iter_unpack('<HH', dna[p:p + 4 * nf])]
            if types[ti] == b'FileSelectParams':
                if fields[:2] != [(b'char', b'title[96]'), (b'char', b'dir[1090]')]:
                    raise ValueError('unrecognized directory layout')
            elif fields[0][0] != b'FileSelectParams':
                raise ValueError('unrecognized asset browser layout')
            targets[idx] = lengths[ti]
        p += nf * 4
    for index, start, size, n in blocks:
        if index in targets:
            stride = targets[index]
            if size != stride * n or stride < 1186:
                raise ValueError('UI length mismatch')
            for k in range(n):
                yield start + stride * k + 96, 1090


def path_hits(data, root, strict=False):
    """Report offsets only. Also cover UTF-16LE Windows fields."""
    result = {}
    def put(key, positions):
        offsets = list(positions)
        if offsets:
            result[key] = offsets[:20]
    drive = DRIVE if strict else re.compile(rb'[A-Za-z]:[\\/][\w .-]{2,}')
    put('drive', (m.start() for m in drive.finditer(data)))
    put('drive_wide', (m.start() for m in re.finditer(rb'[A-Za-z]\0:\0[\\/]\0', data)))
    put('home_path', (m.start() for m in re.finditer(rb'(?i)[\\/](?:users|home)[\\/]([^\\/\0]+)[\\/]', data)))
    folded = data.lower()
    for key, token in [('user', os.getenv('USERNAME') or os.getenv('USER') or ''),
                       ('project', root.name), ('home', str(Path.home())), ('workspace', str(root))]:
        if not token:
            continue
        for codec in ('utf8', 'utf-16le'):
            term = token.lower().encode(codec)
            if len(term) < 4 and key == 'user':
                term = re.escape(os.sep.encode(codec)) + re.escape(term) + re.escape(os.sep.encode(codec))
            else:
                term = re.escape(term)
            put(key + '_' + codec, (m.start() for m in re.finditer(term, folded)))
    return result


def chunks(data):
    if not data.startswith(PNG):
        raise ValueError('invalid PNG')
    pos = 8
    types = []
    while pos < len(data):
        n, tag = struct.unpack_from('>I4s', data, pos)
        end = pos + n + 12
        body = data[pos + 8:end - 4]
        if end > len(data) or zlib.crc32(tag + body) != struct.unpack_from('>I', data, end - 4)[0]:
            raise ValueError('bad chunk length/CRC')
        types.append(tag)
        yield tag, body, data[pos:end]
        pos = end
        if tag == b'IEND':
            break
    if pos != len(data) or not types or types[0] != b'IHDR' or types[-1] != b'IEND' or b'IDAT' not in types:
        raise ValueError('invalid PNG structure')


def strip_png(path):
    data = path.read_bytes()
    clean = PNG + b''.join(chunk for tag, _, chunk in chunks(data) if tag not in TEXT | {b'eXIf', b'tIME'})
    if clean != data:
        path.write_bytes(clean)
    rec = scan_file(path)
    if rec['issues']:
        raise ValueError('unsafe PNG metadata')


def scan_file(path, root=None):
    root = root or Path.cwd()
    data = path.read_bytes()
    issues = {}
    rec = dict(file=path.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), issues=issues)
    if re.fullmatch(r'\.blend(?:\d+|@)?', path.suffix.lower()):
        fmt, plain = decode_blend(data)
        fields = list(ui_fields(plain))
        rec.update(codec=fmt, decoded_bytes=len(plain), ui_directory_offsets=[p for p, n in fields])
        for key, buf in [('raw', data), ('decoded', plain)]:
            # Arbitrary compressed data can contain an isolated letter-colon-slash.
            # Keep the exact triple count, and require readable path bytes for
            # a compressed-stream finding. Scan decoded fields unconditionally.
            rec[key + '_drive_prefixes'] = sum(1 for _ in DRIVE.finditer(buf))
            hits = path_hits(buf, root, strict=(key == 'decoded' or fmt == 'raw'))
            rec[key + '_hits'] = sum(map(len, hits.values()))
            if hits:
                issues[key] = hits
        dirty = [p for p, n in fields if any(plain[p:p+n])]
        if dirty:
            issues['nonempty_ui_directories'] = dirty
    elif path.suffix.lower() == '.png':
        rec['chunks'] = []
        for tag, buf, _ in chunks(data):
            name = tag.decode('ascii')
            if name not in rec['chunks']:
                rec['chunks'].append(name)
            if tag == b'IDAT':
                continue
            if tag in TEXT:
                issues.setdefault('text_chunks', []).append(name)
            if tag in (b'zTXt', b'iCCP'):
                buf += b'\0' + zlib.decompress(buf.split(b'\0', 1)[1][1:])
            elif tag == b'iTXt':
                v = buf.split(b'\0', 1)[1]
                if v[0]:
                    buf += b'\0' + zlib.decompress(v[2:].split(b'\0', 2)[2])
            hits = path_hits(buf, root)
            if hits:
                issues.setdefault(name, []).append(hits)
    elif path.suffix.lower() == '.mp4':
        # ISO BMFF metadata plus encoder SEI for this video-only, 4-byte AVCC file.
        pos = 0
        sei = 0
        boxes = []
        while pos < len(data):
            size, tag = struct.unpack_from('>I4s', data, pos)
            start = pos + 8
            if size == 1:
                size, = struct.unpack_from('>Q', data, start)
                start += 8
            end = pos + size
            if end < start or end > len(data):
                raise ValueError('bad video box')
            boxes.append(tag)
            if tag == b'mdat':
                while start < end:
                    n, = struct.unpack_from('>I', data, start)
                    start += 4
                    if not n or start+n > end:
                        raise ValueError('bad AVC length')
                    if (data[start] & 31) == 6:
                        sei += 1
                        hits = path_hits(data[start:start+n], root)
                        if hits:
                            issues['sei'] = hits
                    start += n
            else:
                hits = path_hits(data[start:end], root)
                if hits:
                    issues['metadata'] = hits
            pos = end
        if b'moov' not in boxes or b'mdat' not in boxes:
            raise ValueError('incomplete video')
        rec['sei_units'] = sei
    else:
        raise ValueError('unsupported format')
    return rec


def audit_files(root, extra=()):
    paths = set(extra)
    for directory in (root, root / 'previews', root / 'scripts'):
        for path in directory.glob('*') if directory == root else directory.rglob('*'):
            if path.is_file() and re.fullmatch(r'\.(?:blend(?:\d+|@)?|png|mp4)', path.suffix, re.I):
                paths.add(path)
    reports = []
    for path in sorted(paths):
        try:
            reports.append(scan_file(path, root))
        except Exception as exc:
            reports.append(dict(file=path.name, issues={'unreadable': type(exc).__name__}))
    return reports


if __name__ == '__main__':
    # Keep the importable checks and the command-line audit on the same code path.
    import json
    project = Path(__file__).resolve().parents[1]
    results = audit_files(project)
    main = project / 'gt_duplex_lab_space.blend'
    failures = [r['file'] for r in results if r['issues']]
    directories = []
    if not main.is_file():
        failures.append('missing main scene')
    elif main.name not in failures:
        codec, decoded = decode_blend(main.read_bytes())
        directories = [dict(offset=p, length=n, nonzero_bytes=sum(bool(b) for b in decoded[p:p+n]))
                       for p, n in ui_fields(decoded)]
        if codec != 'zstd' or not directories or any(x['nonzero_bytes'] for x in directories):
            failures.append('scene compression or UI directory')
    print(json.dumps(dict(files=results, directories=directories, failures=failures,
                          status='FAIL' if failures else 'PASS'), indent=2))
    raise SystemExit(int(bool(failures)))
