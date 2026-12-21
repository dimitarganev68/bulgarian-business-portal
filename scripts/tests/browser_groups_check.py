import asyncio
import base64
import importlib.util
import json
import os
import time
from pathlib import Path
from playwright.async_api import async_playwright, expect

spec = importlib.util.spec_from_file_location('groups_check', Path(__file__).resolve().parents[1] / 'groups_check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
backend = os.environ['VITE_SUPABASE_URL'].rstrip('/')
user = {'id': '00000000-0000-4000-8000-000000000001', 'aud': 'authenticated', 'role': 'authenticated', 'email': 'monitor@example.invalid', 'app_metadata': {'provider': 'email'}, 'user_metadata': {'full_name': 'Проверка'}, 'created_at': '2026-01-01T00:00:00Z'}
def enc(v): return base64.urlsafe_b64encode(json.dumps(v).encode()).decode().rstrip('=')
token = enc({'alg':'HS256','typ':'JWT'}) + '.' + enc({'sub': user['id'], 'aud': 'authenticated', 'role': 'authenticated', 'exp': int(time.time()) + 3600}) + '.test'

async def main():
    Path('/tmp/browser/groups-check').mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for case in ('empty_success', 'groups_failure', 'login_failure'):
            context = await browser.new_context(viewport={'width':1280,'height':1800})
            async def respond(route):
                url = route.request.url
                if '/auth/v1/token' in url:
                    if case == 'login_failure':
                        return await route.fulfill(status=400, json={'error':'invalid_grant','error_description':'Invalid login credentials'})
                    return await route.fulfill(json={'access_token':token,'token_type':'bearer','expires_in':3600,'expires_at':int(time.time())+3600,'refresh_token':'test-refresh','user':user})
                if '/auth/v1/user' in url:
                    return await route.fulfill(json=user)
                if '/rest/v1/profiles' in url:
                    return await route.fulfill(json={'full_name':'Проверка'})
                if '/rest/v1/groups' in url:
                    if case == 'groups_failure': return await route.fulfill(status=403, json={'code':'42501','message':'test denied'})
                    return await route.fulfill(json=[])
                return await route.fulfill(json=[])
            await context.route(backend + '/**', respond)
            state = {'success':False, 'stage':'configuration', 'http_status':None}
            try:
                await check.check_in_context(context, 'http://localhost:8080', 'monitor@example.invalid', 'test-only-password', backend, state)
                if case == 'empty_success':
                    assert state['success'] and state['stage'] == 'complete', state
                    page = context.pages[0]
                    await expect(page.get_by_text('Няма добавени групи.', exact=True)).to_be_visible()
                    await page.screenshot(path='/tmp/browser/groups-check/success.png')
                elif case == 'groups_failure':
                    assert not state['success'] and state['stage'] == 'groups_data' and state['http_status'] == 403, state
                else:
                    assert not state['success'] and state['stage'] == 'sign_in' and state['http_status'] == 400, state
                print(case + ': OK')
            except Exception:
                for page in context.pages:
                    print(await page.locator('body').aria_snapshot())
                raise
            await context.close()
        await browser.close()
asyncio.run(main())
