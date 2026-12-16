"""Run against a local production build with Playwright and Chromium."""
import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'dist'
SITE = 'https://lab.russvaccaro.com/'
errors = []


def serve(route):
    url = urlsplit(route.request.url)
    assert url.hostname == urlsplit(SITE).hostname, route.request.url
    if url.path == '/api/auth/session':
        route.fulfill(json={'authenticated': False})
        return
    file = BUILD / url.path.lstrip('/')
    if file.is_dir():
        file /= 'index.html'
    assert file.is_file(), file
    route.fulfill(path=str(file))


def check_pages(page):
    for file in sorted(BUILD.rglob('*.html')):
        url = SITE + file.relative_to(BUILD).as_posix().removesuffix('index.html')
        page.goto(url)
        assert page.locator('main#main-content').count() == 1
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({'width': width, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth') <= width, (url, width)
        for href in page.locator('a[href]').evaluate_all('links => links.map(a => a.href)'):
            target = urlsplit(urljoin(url, href))
            if target.hostname == urlsplit(SITE).hostname:
                if target.path.startswith('/api/'):
                    assert (ROOT / (target.path.lstrip('/') + '.mjs')).is_file(), href
                    continue
                path = BUILD / target.path.lstrip('/')
                assert (path / 'index.html' if path.is_dir() else path).is_file(), (url, href)
                if target.fragment and target.path == urlsplit(url).path:
                    assert page.evaluate('id => !!document.getElementById(id)', target.fragment), href
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(SITE)
    for selector in ('.skip-link', '.brand', '.site-nav a'):
        page.keyboard.press('Tab')
        assert page.locator(selector).first.evaluate('e => e === document.activeElement'), selector
    page.locator('.theme-toggle').click()
    page.reload()
    assert page.locator('html').get_attribute('data-theme') == 'dark'
    assert any(c['name'] == 'rv-theme' for c in page.context.cookies())
    page.locator('.theme-toggle').click()


def new_page(browser):
    page = browser.new_page(color_scheme='light')
    page.set_default_timeout(5000)
    page.route('**/*', serve)
    page.on('pageerror', lambda error: errors.append(str(error)))
    return page


def check_tools(page):
    page.goto(SITE + 'sales/pov-builder/')
    field = page.locator('textarea').first
    field.fill('First call')
    page.reload()
    assert field.input_value() == 'First call'

    page.goto(SITE + 'sales/meddpicc/')
    for option in page.locator("input[type=radio][value='3']").all():
        option.locator('..').click()
    assert page.inner_text('#score-percent') == '100%'
    assert page.inner_text('#evidence-total') == '0 / 8'
    assert page.inner_text('#health-label') == 'Evidence incomplete'
    page.locator('textarea').first.fill('Example note')
    page.reload()
    assert page.inner_text('#evidence-total') == '1 / 8'
    with page.expect_download() as download:
        page.click('#download-review')
    assert 'Example note' in download.value.path().read_text()
    page.once('dialog', lambda dialog: dialog.accept())
    page.click('#reset-scorecard')
    page.reload()
    assert page.inner_text('#score-percent') == '0%'

    page.goto(SITE + 'reading/')
    if page.locator('.book-card').count() == 12 and page.is_visible('#next-page'):
        page.click('#next-page')
        assert page.inner_text('#result-count').startswith('13–')
    page.click('#change-view')
    page.select_option('#status-filter', 'Reading')
    page.reload()
    assert page.input_value('#status-filter') == 'Reading'
    assert page.inner_text('#change-view') == 'List view'
    page.fill('#book-search', 'zzzz-nonexistent-book')
    page.click('#empty-clear')
    assert page.input_value('#status-filter') == 'all'
    assert page.locator('.book-card').count() <= 12

    page.evaluate("""localStorage.setItem('rv-lab-scratchpad-v1',
                     JSON.stringify({body: 'Legacy note'}))""")
    page.goto(SITE + 'tools/scratchpad/')
    assert page.input_value('#scratchpad-editor') == 'Legacy note'
    page.fill('#scratchpad-editor', 'Edited note')
    page.click('#previous-day')
    page.click('#open-today')
    assert page.input_value('#scratchpad-editor') == 'Edited note'


def check_storage(browser):
    for case in ['blocked', 'malformed']:
        page = new_page(browser)
        if case == 'blocked':
            page.add_init_script("""for (const key of ['localStorage','sessionStorage']) {
                Object.defineProperty(window, key, {get() {throw new Error('blocked')}});
            }""")
        else:
            page.goto(SITE)
            page.evaluate("""() => {
              localStorage.setItem('rv-lab-learning-decks-v1', '{"bags":{"all":42}}');
              localStorage.setItem('rv-lab-interview-settings-v1', '{"practiced":null}');
              sessionStorage.setItem('rv-lab-interview-queues-v1', '{"queues":null}');
              localStorage.setItem('rv-lab-meddpicc-v1', '{');
              localStorage.setItem('rv-lab-pov-builder-v1', '{');
            }""")
        page.goto(SITE + 'sales/interview/')
        page.click('#next-question')
        page.click('#practiced-button')
        assert page.inner_text('#practiced-count') == '1'
        page.goto(SITE + 'learning/')
        page.click('#new-mix')
        assert page.locator('[data-card-id]:visible').count() > 0
        for path in ['sales/meddpicc/', 'sales/pov-builder/']:
            page.goto(SITE + path)
            if case == 'malformed':
                assert 'Could not load' in page.inner_text('#save-state')
            page.locator('textarea').first.fill('Test note')
            if case == 'blocked':
                assert 'Not saved' in page.inner_text('#save-state')
        if case == 'blocked':
            page.goto(SITE + 'tools/scratchpad/')
            page.fill('#scratchpad-editor', 'Unsaved')
            page.wait_for_selector('#save-state[data-status="error"]')
        page.close()


with sync_playwright() as playwright:
    for redirect in json.loads((ROOT / 'vercel.json').read_text())['redirects']:
        assert (BUILD / redirect['destination'].strip('/') / 'index.html').exists(), redirect
    browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page = new_page(browser)
    check_pages(page)
    check_tools(page)
    check_storage(browser)
    assert not errors, errors
    browser.close()
    print('Lab smoke checks passed')
