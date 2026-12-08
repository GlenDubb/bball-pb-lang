from pathlib import Path

import pytest

from bballpb.parser import PlaybookParser

PLAYS = Path(__file__).parent.parent / 'plays'


def parse(text):
    parser = PlaybookParser()
    return parser.parse_text(text), parser.get_errors()


def row(*cols):
    return '\t'.join(cols) + '\n'


@pytest.mark.parametrize('play', sorted(PLAYS.glob('*.play')), ids=lambda p: p.name)
def test_sample_plays_parse(play):
    parser = PlaybookParser()
    assert parser.parse_file(play) is not None, parser.get_errors()


def test_basic_row():
    plays, errors = parse(row('s1', 'o1', 'cut', 'X11', '[P11]', '100', 'Go'))
    assert errors == []
    action = plays['s1']['o1'][0]
    assert action['action'] == 'cut'
    assert action['targets'] == ['P11']
    assert action['duration'] == 100
    assert action['comment'] == 'Go'
    assert action['line'] == 1


def test_phases_sort_numerically():
    text = ''.join(row(f's{n}', 'o1', 'wait', 'A1', '[]', '100') for n in (10, 2, 1))
    plays, _ = parse(text)
    assert list(plays) == ['s1', 's2', 's10']


def test_comments_and_blank_lines_ignored():
    plays, errors = parse('# header\n\n' + row('s1', 'o1', 'wait', 'A1', '[]', '100') + '  # trailing\n')
    assert errors == []
    assert list(plays['s1']) == ['o1']


def test_actions_keep_file_order():
    text = row('s1', 'o1', 'pass', 'P11', '[o2]', '20') + row('s1', 'o1', 'cut', 'P11', '[P19]', '80')
    plays, _ = parse(text)
    assert [a['action'] for a in plays['s1']['o1']] == ['pass', 'cut']


@pytest.mark.parametrize('cols, message', [
    (('s1', 'o1', 'cut', 'X11', '[P11]'), 'Not enough columns'),
    (('p1', 'o1', 'cut', 'X11', '[P11]', '100'), 'Invalid phase label'),
    (('s1', 'x1', 'cut', 'X11', '[P11]', '100'), 'Invalid player/ball label'),
    (('s1', 'o1', 'cut:flair:3', 'X11', '[P11]', '100'), 'Invalid player action'),
    (('s1', 'b1', 'cut', 'X11', '[P11]', '100'), 'Invalid basketball action'),
    (('s1', 'o1', 'cut', 'Z11', '[P11]', '100'), 'Invalid start grid'),
    (('s1', 'o1', 'cut', 'X11', 'P11', '100'), 'square brackets'),
    (('s1', 'o1', 'cut', 'X11', '[o2]', '100'), 'one grid code target'),
    (('s1', 'o1', 'screen', 'X11', '[K14]', '100'), 'two grid code targets'),
    (('s1', 'o1', 'pass', 'X11', '[K14]', '100'), 'one player label target'),
    (('s1', 'o1', 'pass:read', 'X11', '[]', '100'), 'one or more player'),
    (('s1', 'o1', 'pass:read', 'X11', '[K14]', '100'), 'one or more player'),
    (('s1', 'o1', 'wait', 'X11', '[K14]', '100'), 'empty target'),
    (('s1', 'b1', 'passed_to', 'X11', '[K14]', '100'), 'one player label target'),
    (('s1', 'b1', 'shot', 'X11', '[o1]', '100'), 'one grid code target'),
    (('s1', 'o1', 'cut', 'X11', '[P11]', 'lots'), 'Must be an integer'),
    (('s1', 'o1', 'cut', 'X11', '[P11]', '150'), 'between 0 and 100'),
])
def test_invalid_rows(cols, message):
    plays, errors = parse(row(*cols))
    assert plays is None
    assert len(errors) == 1 and message in errors[0], errors


def test_total_duration_over_100():
    text = row('s1', 'o1', 'cut', 'X11', '[P11]', '60') + row('s1', 'o1', 'cut', 'P11', '[P19]', '60')
    plays, errors = parse(text)
    assert plays is None
    assert 'exceeds 100%' in errors[0]
