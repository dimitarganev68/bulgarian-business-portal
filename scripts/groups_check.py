"""Еднократна проверка на /grupi. Графикът се управлява от GitHub Actions."""
import asyncio
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def valid_base_url(value):
    parsed = urlparse(value)
    return (parsed.scheme == 'https' or (parsed.scheme == 'http' and parsed.hostname in ('localhost', '127.0.0.1'))) and bool(parsed.hostname) and not parsed.username and not parsed.password and parsed.path in ('', '/') and not parsed.query and not parsed.fragment


def valid_groups(data):
    return isinstance(data, list) and all(isinstance(row, dict) and type(row.get('id')) is int and isinstance(row.get('name'), str) and isinstance(row.get('comment'), str) for row in data)


async def check_in_context(context, base_url, email, password, backend_url, state):
    from playwright.async_api import expect
    expect.set_options(timeout=15_000)
    page = await context.new_page()
    runtime_errors = []
    page.on('pageerror', lambda _error: runtime_errors.append(True))
    origin = urlparse(base_url)
    backend = urlparse(backend_url)

    def backend_response(response, path):
        parsed = urlparse(response.url)
        return parsed.scheme == backend.scheme and parsed.netloc == backend.netloc and parsed.path == path

    state['stage'] = 'sign_in'
    await page.goto(base_url + '/auth', wait_until='domcontentloaded', timeout=30_000)
    # Never submit credentials after a redirect to another origin.
    current = urlparse(page.url)
    if (current.scheme, current.netloc) != (origin.scheme, origin.netloc):
        return
    panel = page.get_by_role('tabpanel', name='Вход', exact=True)
    await expect(panel).to_be_visible()
    await panel.get_by_label('Имейл', exact=True).fill(email)
    await panel.get_by_label('Парола', exact=True).fill(password)
    async with page.expect_response(lambda r: backend_response(r, '/auth/v1/token')) as login:
        await panel.get_by_role('button', name='Вход', exact=True).click()
    login_response = await login.value
    state['http_status'] = login_response.status
    if login_response.status != 200:
        return
    await expect(page.get_by_role('heading', name='Начална', exact=True)).to_be_visible()
    state['stage'] = 'navigation'
    async with page.expect_response(lambda r: backend_response(r, '/rest/v1/groups')) as groups:
        navigation = await page.goto(base_url + '/grupi', wait_until='domcontentloaded', timeout=30_000)
    if navigation is None or navigation.status != 200:
        state['http_status'] = navigation.status if navigation else None
        return
    state['stage'] = 'groups_data'
    response = await groups.value
    state['http_status'] = response.status
    if response.status != 200:
        return
    data = await response.json()
    if not valid_groups(data):
        return
    state['stage'] = 'page_ready'
    await expect(page.get_by_role('heading', name='Групи', exact=True)).to_be_visible()
    await expect(page.get_by_role('button', name='Добавяне', exact=True)).to_be_visible()
    table = page.get_by_role('table')
    await expect(table).to_be_visible()
    await expect(table.get_by_text('Зареждане...', exact=True)).to_have_count(0)
    await expect(table.get_by_role('button', name='ID', exact=True)).to_be_visible()
    await expect(table.get_by_role('button', name='Име', exact=True)).to_be_visible()
    await expect(table.get_by_role('button', name='Коментар', exact=True)).to_be_visible()
    await expect(table.get_by_role('row')).to_have_count(2 + max(1, len(data)))
    if not data:
        await expect(table.get_by_text('Няма добавени групи.', exact=True)).to_be_visible()
    if urlparse(page.url).path != '/grupi' or runtime_errors:
        return
    state.update(success=True, stage='complete')


async def check_page(base_url, email, password, backend_url, state):
    from playwright.async_api import async_playwright
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            context = await browser.new_context(viewport={'width': 1280, 'height': 1800})
            await check_in_context(context, base_url, email, password, backend_url, state)
        finally:
            await browser.close()


def persist(result, backend_url, key):
    # The privileged logging key is used here only, never in the browser.
    headers = {'apikey': key, 'Content-Type': 'application/json', 'Prefer': 'resolution=ignore-duplicates,return=minimal'}
    if not key.startswith('sb_'):
        headers['Authorization'] = 'Bearer ' + key
    request = Request(backend_url.rstrip('/') + '/rest/v1/page_check_runs?on_conflict=id', data=json.dumps(result).encode(), headers=headers, method='POST')
    with urlopen(request, timeout=20) as response:
        if response.status not in (200, 201, 204):
            raise RuntimeError('Записът е неуспешен')


def main():
    started = time.monotonic()
    state = {'id': str(uuid.uuid4()), 'page_path': '/grupi', 'success': False, 'stage': 'configuration', 'http_status': None, 'checked_at': datetime.now(timezone.utc).isoformat()}
    backend = os.environ.get('SUPABASE_URL', '').rstrip('/')
    key = os.environ.get('SUPABASE_SERVICE_ROLE_KEY', '')
    base = os.environ.get('GROUPS_CHECK_BASE_URL', '').rstrip('/')
    email = os.environ.get('GROUPS_CHECK_EMAIL', '')
    password = os.environ.get('GROUPS_CHECK_PASSWORD', '')
    if valid_base_url(base) and email and password and valid_base_url(backend):
        try:
            asyncio.run(asyncio.wait_for(check_page(base, email, password, backend, state), timeout=90))
        except TimeoutError:
            state['success'] = False
            state['stage'] = 'timeout'
        except Exception:
            # No exception text, page snapshots, user data or credentials in logs.
            pass
    state['duration_ms'] = max(0, round((time.monotonic() - started) * 1000))
    try:
        if not valid_base_url(backend) or not key:
            raise RuntimeError('Липсва конфигурация за запис')
        persist(state, backend, key)
    except Exception:
        # Preserve the result for manual replay when the database is unavailable.
        output = Path(os.environ.get('GROUPS_CHECK_OUTPUT', '/tmp/groups-check-result.json'))
        output.write_text(json.dumps(state), encoding='utf-8')
        print('Неуспешен запис в базата; резултатът е запазен локално.')
        return 2
    print('Проверка: ' + ('успех' if state['success'] else 'неуспех') + '; етап: ' + state['stage'] + '; резултатът е записан в базата.')
    return 0 if state['success'] else 1


if __name__ == '__main__':
    sys.exit(main())
