#!/usr/bin/env python3
"""Проверка курсовой через https://text.ru/api-check/manual и https://text.ru/neuro/api."""
import argparse
from datetime import datetime
import getpass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zoneinfo import ZoneInfo
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'view' / 'build'
OUT = ROOT / 'model' / 'checks'
MOSCOW = ZoneInfo('Europe/Moscow')
INPUT = OUT / 'preview.txt'
API = 'https://api.text.ru'
NEURO = '/neurotools/api/v1'
DETECTOR = NEURO + '/task/detector'
KEYCHAIN_ITEM = ['-s', 'wis-reconstruction.text.ru', '-a', 'TEXT_RU_USERKEY']


def save_key():
    if sys.platform != 'darwin' or not sys.stdin.isatty():
        raise ValueError('Запустите set-key в терминале macOS')
    print('Введите User Key с https://text.ru/api-check в запросе связки ключей.', flush=True)
    # Последний флаг -w без аргумента включает скрытый ввод в самой security.
    subprocess.run(['/usr/bin/security', 'add-generic-password', *KEYCHAIN_ITEM,
                    '-U', '-w'], check=True)
    print('Ключ сохранён в связке ключей macOS.')


def load_key():
    key = os.getenv('TEXT_RU_USERKEY')
    if not key and sys.platform == 'darwin':
        result = subprocess.run(['/usr/bin/security', 'find-generic-password',
                                 *KEYCHAIN_ITEM, '-w'], capture_output=True, text=True)
        if result.returncode == 0:
            key = result.stdout.strip()
        elif result.returncode != 44:  # errSecItemNotFound
            raise ValueError('Не удалось прочитать ключ. Проверьте доступ к связке ключей macOS.')
    if not key and sys.stdin.isatty():
        key = getpass.getpass('User Key из https://text.ru/api-check: ').strip()
    if not key:
        raise ValueError('Сохраните ключ через set-key или укажите TEXT_RU_USERKEY')
    return key


def preview(first, last):
    if not 1 <= first <= last:
        raise ValueError('Неверный диапазон страниц')
    raw = subprocess.check_output(['pdftotext', '-f', str(first), '-l', str(last),
                                   str(BUILD / 'coursework.pdf'), '-'], encoding='utf8')
    pages = []
    for number, page in enumerate(raw.split('\f'), first):
        lines = page.strip().splitlines()
        if lines and lines[-1].strip() == str(number):
            lines.pop()
        pages.append('\n'.join(lines).strip())
    text = '\n\n'.join(filter(None, pages))
    INPUT.write_text(text, encoding='utf8')
    print(f'{INPUT} ({len(text)} символов). Проверьте текст перед отправкой.')


def request(path, key, data=None):
    headers = {}
    if path.startswith(NEURO):
        headers['X-USERKEY'] = key
        headers['Content-Type'] = 'application/json'
        body = None if data is None else json.dumps(data, ensure_ascii=False).encode()
    else:
        body = urlencode(dict(data, userkey=key)).encode()
    with urlopen(Request(API + path, body, headers), timeout=40) as response:
        result = json.load(response)
    if result.get('error_code') and str(result['error_code']) != '181':
        raise ValueError(f"TEXT.RU {result['error_code']}: {result.get('error_desc', '')}")
    return result


def report_path(mode, uid, checked_at, text):
    name = f'{mode}-{uid}.json'
    existing = next(OUT.glob('*/' + name), None)
    if existing:
        return existing
    stamp = checked_at.strftime('%Y-%m-%d_%H-%M')
    folder = OUT / stamp
    suffix = 1
    while True:
        snapshot = folder / 'preview.txt'
        try:
            folder.mkdir()
        except FileExistsError:
            if text is not None and snapshot.exists() and snapshot.read_text(encoding='utf8') == text:
                break
            suffix += 1
            folder = OUT / f'{stamp}_{suffix}'
        else:
            if text is not None:
                snapshot.write_text(text, encoding='utf8')
            else:
                print('Для этого ID нет локальной копии отправленного текста.', file=sys.stderr)
            break
    return folder / name


def report(mode, uid, key, text=None):
    if not re.fullmatch('[a-zA-Z0-9_-]+', uid):
        raise ValueError('Неверный идентификатор проверки')
    # Сохраняем отправленный текст до опроса, чтобы --id работал и после таймаута.
    pending = OUT / f'.{mode}-{uid}.pending'
    if text is not None:
        pending.write_text(text, encoding='utf8')
    elif pending.exists():
        text = pending.read_text(encoding='utf8')
    for _ in range(24):
        if mode == 'unique':
            data = request('/post', key, {'uid': uid, 'jsonvisible': 'detail'})
            if 'text_unique' in data:
                print(f"Уникальность — {data['text_unique']}%")
                break
            if str(data.get('error_code')) != '181':
                raise ValueError('В ответе нет результата проверки')
        else:
            data = request(DETECTOR + '/' + uid, key)
            if data.get('status') == 'READY':
                print(json.dumps(data['result'], ensure_ascii=False))
                break
            if data.get('status') in ('FAILED', 'ERROR', 'CANCELED'):
                raise ValueError('Ошибка проверки ИИ: ' + data['status'])
        time.sleep(5)
    else:
        raise ValueError('Проверка ещё идёт. Запросите результат по ID без повторной отправки.')
    path = report_path(mode, uid, datetime.now(MOSCOW), text)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    pending.unlink(missing_ok=True)
    print(path)


def main():
    parser = argparse.ArgumentParser(description='TEXT.RU. Отправка текста только с --send.')
    commands = parser.add_subparsers(dest='command', required=True)
    local = commands.add_parser('preview', help='извлечь текст из PDF локально (по умолчанию стр. 4–19)')
    local.add_argument('--first', type=int, default=4)
    local.add_argument('--last', type=int, default=19)
    commands.add_parser('balance', help='проверить баланс символов')
    commands.add_parser('set-key', help='сохранить или обновить ключ в связке ключей macOS')
    for mode, name in [('unique', 'уникальность'), ('ai', 'ИИ-детектор')]:
        check = commands.add_parser(mode, help=name)
        group = check.add_mutually_exclusive_group(required=True)
        group.add_argument('--send', nargs='?', const=INPUT, type=Path, metavar='FILE',
                           help='платная отправка текста UTF-8 (по умолчанию preview.txt)')
        group.add_argument('--id', help='получить готовый результат по ID')
    args = parser.parse_args()
    if args.command == 'set-key':
        return save_key()
    os.umask(0o077)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.command == 'preview':
        return preview(args.first, args.last)
    text = None
    if getattr(args, 'send', None):
        text = args.send.read_text(encoding='utf8').strip()
        if not text or (args.command == 'unique' and not 100 <= len(text) <= 150000):
            raise ValueError('Нужен непустой текст, для уникальности от 100 до 150000 символов')
    key = load_key()
    if args.command == 'balance':
        print(request('/account', key, {'method': 'get_packages_info'}))
        return
    uid = args.id
    if args.send:
        if args.command == 'unique':
            uid = request('/post', key, {'text': text, 'copying': 'noadd'})['text_uid']
        else:
            uid = request(DETECTOR, key, {'text': text})['taskId']
    print(f'Получение результата: {sys.argv[0]} {args.command} --id {uid}', flush=True)
    report(args.command, str(uid), key, text)


if __name__ == '__main__':
    try:
        main()
    except HTTPError as error:
        sys.exit(f'TEXT.RU: HTTP {error.code} ({error.reason})')
    except (ValueError, KeyError, URLError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
