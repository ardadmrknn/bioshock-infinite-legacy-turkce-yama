from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXE = Path('Binaries', 'Win32', 'BioShockInfinite.exe')
LOCALIZATION = Path('XGame', 'Localization', 'INT')


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def steam_game() -> Path:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as key:
            steam = Path(winreg.QueryValueEx(key, 'SteamPath')[0])
    except OSError:
        steam = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Steam'
    libraries = [steam]
    listing = steam / 'steamapps' / 'libraryfolders.vdf'
    if listing.is_file():
        paths = re.findall(r'"path"\s+"([^"]+)"', listing.read_text(encoding='utf-8-sig'))
        libraries.extend(Path(path.replace('\\\\', '\\')) for path in paths)
    for lib in libraries:
        game = lib / 'steamapps' / 'common' / 'BioShock Infinite'
        if (game / EXE).is_file():
            return game
    raise ValueError('Steam oyun klasörü bulunamadı. --game ile konumunu belirt.')


def verify_game(game, data):
    if not (game / EXE).is_file() or not (game / LOCALIZATION).is_dir():
        raise ValueError(f'BioShock Infinite kurulum dizini bulunamadı: {game}')
    if digest((game / EXE).read_bytes()) != data['gameExeSha256']:
        raise ValueError(f'Bu dosya Steam build {data["steamBuild"]} ile eşleşmiyor.')


def ensure_game_closed():
    cmd = ['tasklist.exe', '/FI', 'IMAGENAME eq BioShockInfinite.exe', '/FO', 'CSV', '/NH']
    raw = subprocess.check_output(cmd)
    rows = csv.reader(raw.decode('ascii', errors='replace').splitlines())
    if any(row and row[0].casefold() == 'bioshockinfinite.exe' for row in rows):
        raise ValueError('Devam etmeden önce BioShock Infinite’i kapat.')


def extractor():
    for folder in dict.fromkeys(os.environ.get(k, '') for k in ('ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432')):
        if not folder:
            continue
        path = Path(folder) / 'WinRAR' / 'UnRAR.exe'
        if path.is_file():
            return [str(path), 'x', '-idq', '-o-'], True
        path = Path(folder) / '7-Zip' / '7z.exe'
        if path.is_file():
            return [str(path), 'x', '-y'], False
    raise ValueError('V2.0 arşivini açmak için WinRAR veya 7-Zip kur. Çıkardığın INT klasörünü --source-dir ile de verebilirsin.')


def extract_v2(archive, temporary, data):
    cmd, unrar = extractor()
    if digest(archive.read_bytes()) == data['originalRarSha256']:
        outer = temporary / 'DH'
        outer.mkdir()
        unpack(cmd, unrar, archive, outer)
        installer, = outer.glob('*.exe')
        archive = installer
    if digest(archive.read_bytes()) != data['originalArchiveSha256']:
        raise ValueError('Arşiv bilinen DH V2.0 kurulumuyla eşleşmiyor. README’deki kaynağı kontrol et.')
    unpack(cmd, unrar, archive, temporary)
    return temporary / 'INT'


def unpack(cmd, unrar, archive, destination):
    dest = str(destination)
    args = [str(archive), dest + os.sep] if unrar else [str(archive), '-o' + dest]
    subprocess.run(cmd + args, check=True)


def render(raw, patch):
    digest_in = digest(raw)
    if digest_in == patch['resultSha256']:
        return raw
    source = next((item for item in patch['sources'] if item['sha256'] == digest_in), None)
    if source is None:
        raise ValueError(f'Dosya bir Legacy yaması kaynağıyla eşleşmiyor: {patch["name"]}')
    encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'cp1254'
    original = raw.decode(encoding).splitlines()
    rows = (original[row] if isinstance(row, int) else row for row in source['lines'])
    result = '\r\n'.join(rows) + ('\r\n' if patch['trailingCrLf'] else '')
    encoded = b'\xff\xfe' + result.encode('utf-16le')
    if digest(encoded) != patch['resultSha256']:
        raise ValueError(f'Oluşturulan dosyanın özeti eşleşmedi: {patch["name"]}')
    return encoded


def plan(target, original, data):
    patches = {p['name'].casefold(): p for p in data['patches']}
    known_files = {f['name'].casefold(): f for f in data['baseFiles']}
    changes = {}
    for key in known_files.keys() | patches.keys():
        item = known_files.get(key) or patches[key]
        name = item['name']
        path = target / name
        raw = path.read_bytes()
        current_hash = digest(raw)
        patch = patches.get(key)
        if patch and current_hash == patch['resultSha256']:
            continue
        if patch and any(current_hash == s['sha256'] for s in patch['sources']):
            result = render(raw, patch)
        else:
            if current_hash not in (item['officialSha256'], item.get('originalSha256')):
                raise ValueError(f'Tanınmayan dil dosyası: {name}. Mevcut çeviriyi yedekle ve temiz oyun dosyalarından başla.')
            if key not in known_files:
                result = render(raw, patch)
            else:
                v2_hash = item['originalSha256']
                if current_hash == v2_hash:
                    v2 = raw
                elif original:
                    v2 = (original / name).read_bytes()
                    if digest(v2) != v2_hash:
                        raise ValueError(f'V2.0 dosyası beklenen içerikle eşleşmiyor: {name}')
                else:
                    raise ValueError('Temiz kuruluma önce DH V2.0 kaynağı gerekiyor. Arşivi Kur.cmd üzerine sürükle veya --source-dir kullan.')
                result = render(v2, patch) if patch else v2
        if result != raw:
            changes[name] = (raw, result)
    return changes


def atomic_write(path, data):
    fd, pending = tempfile.mkstemp(prefix='.bsi-tr-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, path)
    finally:
        Path(pending).unlink(missing_ok=True)


def apply(target, changes):
    if not changes:
        return None
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup_root = Path(os.environ['LOCALAPPDATA']) / 'BioShockInfiniteLegacyTR' / 'Yedekler'
    backup_root.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=stamp + '-', dir=backup_root))
    for name, (old, _) in changes.items():
        (backup / name).write_bytes(old)
    written = []
    try:
        for name, (old, new) in changes.items():
            path = target / name
            if path.read_bytes() != old:
                raise ValueError(f'Kurulum sırasında dosya değişti: {name}')
            atomic_write(path, new)
            written.append(name)
            if path.read_bytes() != new:
                raise OSError(f'Yazma doğrulanamadı: {name}')
    except (Exception, KeyboardInterrupt):
        for name in reversed(written):
            atomic_write(target / name, changes[name][0])
        raise
    return backup


def main():
    parser = argparse.ArgumentParser(description='BioShock Infinite Legacy Edition ana oyun Türkçe yama kurulumu')
    parser.add_argument('archive', nargs='?', type=Path, help='DonanımHaber Türkçe Yama V2.0 kurulum dosyası')
    parser.add_argument('--game', type=Path, help='Steam’deki BioShock Infinite klasörü')
    parser.add_argument('--source-dir', type=Path, help='V2.0 arşivinden elle çıkarılmış INT klasörü')
    parser.add_argument('--check', action='store_true', help='Dosyaları doğrula ve kurulumu yazmadan dene')
    args = parser.parse_args()
    if args.archive and args.source_dir:
        parser.error('Arşiv veya --source-dir seçeneklerinden birini belirt.')
    if os.name != 'nt':
        parser.error('Bu sürüm Windows Steam kurulumu içindir.')
    data = json.loads((ROOT / 'legacy-delta.json').read_text(encoding='utf-8'))
    if data['format'] != 1:
        raise ValueError('Paket biçimi desteklenmiyor.')
    game = (args.game or steam_game()).resolve()
    verify_game(game, data)
    with ExitStack() as stack:
        source = args.source_dir
        if args.archive:
            temporary = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='bsi-v2-')))
            source = extract_v2(args.archive.resolve(), temporary, data)
        changes = plan(game / LOCALIZATION, source, data)
    print(f'{len(changes)} dil dosyası değişecek. Hedef: {game}')
    if args.check:
        return
    ensure_game_closed()
    backup = apply(game / LOCALIZATION, changes)
    if backup:
        print(f'Kurulum tamamlandı. Yedek: {backup}')
    else:
        print('Güncel Türkçe yama zaten kurulu.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Kurulum durdu: {error}', file=sys.stderr)
        sys.exit(1)
