import importlib.machinery
import importlib.util
import os
import sys

import pytest


HERE = os.path.dirname(__file__)
MODULE_PATH = os.path.join(os.path.dirname(HERE), 'atastandings')

loader = importlib.machinery.SourceFileLoader('atastandings', MODULE_PATH)
spec = importlib.util.spec_from_loader('atastandings', loader)
mod = importlib.util.module_from_spec(spec)
loader.exec_module(mod)

STANDINGS = {
    'GA': [
        (1, 'ALICE ADAMS', 90, 'ATLANTA, GA'),
        (2, 'CAROL CLARK', 50, 'MACON, GA'),
        (3, 'DAVE DAVIS', 50, 'AUGUSTA, GA'),
    ],
    'FL': [
        (1, 'BOB BROWN', 70, 'MIAMI, FL'),
        (2, 'ERIN EVANS', 20, 'TAMPA, FL'),
    ],
}


def fake_get_url(args, url, url_type):
    mod.STANDINGS_DATE[url_type] = '2026-01-01'
    if 'code=' not in url:
        return ['<a href="?code=BCOB">BOYS</a>'], False

    state = url.split('state=')[1].split('&')[0]
    lines = ['<!-- CONTENT -->', '<h2 class="text-primary">FORMS BOYS</h2>', '<table>']
    for row in STANDINGS.get(state, []):
        lines += ['<tr>', *[f'<td>{cell}</td>' for cell in row], '</tr>']
    lines += ['</table>', '<!-- CONTENT -->']
    return lines, False


@pytest.fixture
def run(monkeypatch):
    results = []
    monkeypatch.delenv('ATASTANDINGS', raising=False)
    monkeypatch.setattr(mod, 'get_configuration', lambda averbose: {})
    monkeypatch.setattr(mod, 'get_url', fake_get_url)
    monkeypatch.setattr(mod, 'print_info', lambda args, data: results.append(data))

    def _run(*options):
        monkeypatch.setattr(sys, 'argv', ['atastandings', *options])
        mod.main()
        return [(p['place'], p['name']) for info in results[-1]['all_info'] for p in info['places']]

    return _run


DISTRICT = ['--district', 'southeast', '--division-code', 'BCOB']
TOP = ['--top', '--state', 'GA,FL']


def test_district_without_search(run):
    assert run(*DISTRICT) == [
        (1, 'ALICE ADAMS'),
        (2, 'BOB BROWN'),
        (3, 'CAROL CLARK'),
        (3, 'DAVE DAVIS'),
        (5, 'ERIN EVANS'),
    ]


@pytest.mark.parametrize('options', [DISTRICT, TOP])
def test_search_keeps_combined_place(run, options):
    assert run(*options, '--search', 'evans') == [(5, 'ERIN EVANS')]
    assert run(*options, '--search', 'macon') == [(3, 'CAROL CLARK')]


@pytest.mark.parametrize('options', [DISTRICT, TOP])
def test_search_with_maximum_place(run, options):
    assert run(*options, '--search', 'evans', '--maximum-place', '3') == []


def test_state_search_keeps_place(run):
    assert run('--state', 'GA', '--search', 'clark') == [(2, 'CAROL CLARK')]
