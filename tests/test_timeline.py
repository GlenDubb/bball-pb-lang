import math

import pytest

from bballpb.court import Court
from bballpb.geometry import action_path, point_along
from bballpb.parser import PlaybookParser
from bballpb.timeline import Timeline


@pytest.fixture(scope='module')
def court():
    return Court()


def build(court, *rows):
    plays = PlaybookParser().parse_text(''.join('\t'.join(r) + '\n' for r in rows))
    assert plays is not None
    return Timeline(plays, court)


def close(a, b, tol=1.5):
    return math.dist(a, b) <= tol


def test_grid_codes(court):
    assert len(court.grid) == 25 * 31
    assert court.pos('A0') is not None and court.pos('Y30') is not None
    assert court.pos('Z1') is None
    # Rows go down the image, columns go across
    assert court.pos('B5')[1] > court.pos('A5')[1]
    assert court.pos('A6')[0] > court.pos('A5')[0]


def test_player_moves_along_cut(court):
    tl = build(court, ('s1', 'o1', 'cut', 'X11', '[P11]', '100'))
    plan = tl.phases[0]
    assert close(plan.player_pos('o1', 0), court.pos('X11'))
    assert close(plan.player_pos('o1', 1), court.pos('P11'))
    mid = plan.player_pos('o1', 0.5)
    expected = ((court.pos('X11')[0] + court.pos('P11')[0]) / 2, (court.pos('X11')[1] + court.pos('P11')[1]) / 2)
    assert close(mid, expected)


def test_players_persist_across_phases(court):
    tl = build(court,
               ('s1', 'o1', 'cut', 'X11', '[P11]', '100'),
               ('s1', 'o2', 'wait', 'D2', '[]', '100'),
               ('s2', 'o2', 'cut', 'D2', '[J3]', '100'))
    s2 = tl.phases[1]
    # o1 has no action in s2 but is still on court where s1 left them
    assert close(s2.player_pos('o1', 0), court.pos('P11'))
    assert close(s2.player_pos('o1', 1), court.pos('P11'))


def test_player_visible_before_first_action(court):
    tl = build(court,
               ('s1', 'o1', 'wait', 'X11', '[]', '100'),
               ('s2', 'o4', 'cut', 'P19', '[F10]', '100'))
    assert close(tl.phases[0].player_pos('o4', 0.5), court.pos('P19'))


def test_durations_run_in_sequence(court):
    tl = build(court,
               ('s1', 'o1', 'wait', 'P11', '[]', '20'),
               ('s1', 'o1', 'cut', 'P11', '[P19]', '80'))
    plan = tl.phases[0]
    assert close(plan.player_pos('o1', 0.1), court.pos('P11'))
    assert close(plan.player_pos('o1', 0.2), court.pos('P11'))
    assert close(plan.player_pos('o1', 1.0), court.pos('P19'))
    assert not close(plan.player_pos('o1', 0.6), court.pos('P11'))


def test_vcut_and_screen_end_at_last_target(court):
    tl = build(court,
               ('s1', 'o1', 'vcut', 'P18', '[P20,N14]', '100'),
               ('s1', 'o2', 'screen:pop', 'K14', '[K14,L16]', '100'))
    plan = tl.phases[0]
    assert close(plan.player_pos('o1', 1), court.pos('N14'))
    assert close(plan.player_pos('o2', 1), court.pos('L16'))


def test_curved_cut_bends(court):
    start, end = court.pos('P19'), court.pos('F10')
    cw = action_path('cut:cw:3', start, [end], court.basket)
    ccw = action_path('cut:ccw:3', start, [end], court.basket)
    straight_mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    cw_mid, ccw_mid = point_along(cw, 0.5), point_along(ccw, 0.5)
    assert math.dist(cw_mid, straight_mid) > 30
    assert math.dist(ccw_mid, straight_mid) > 30
    assert math.dist(cw_mid, ccw_mid) > 60  # bend opposite ways


def test_curve_levels_increase(court):
    start, end = court.pos('P5'), court.pos('P25')
    straight_mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    bends = [math.dist(point_along(action_path(f'cut:cw:{lvl}', start, [end], court.basket), 0.5), straight_mid)
             for lvl in (1, 2, 3)]
    assert bends[0] < bends[1] < bends[2]


def test_ball_pass_follows_passer_timing(court):
    tl = build(court,
               ('s1', 'o1', 'wait', 'X11', '[]', '100'),
               ('s1', 'o2', 'wait', 'D2', '[]', '100'),
               ('s1', 'b1', 'with_player', 'X11', '[o1]', '100'),
               ('s2', 'o1', 'pass', 'X11', '[o2]', '20'),
               ('s2', 'o1', 'cut', 'X11', '[P19]', '80'),
               ('s2', 'b1', 'passed_to', 'X11', '[o2]', '25'))
    s1, s2 = tl.phases
    assert s1.ball_at('b1', 0.5)[1] == 'o1'
    # Still held by o1 at the start of s2, so the pass leaves from o1's hand
    assert close(s2.ball_at('b1', 0.0)[0], s2.hand_pos('o1', 0.0))
    pos, holder = s2.ball_at('b1', 0.1)
    assert holder is None and pos is not None   # in flight
    assert s2.ball_at('b1', 0.24)[1] is None    # still travelling after the 20% pass row
    assert s2.ball_at('b1', 0.25)[1] == 'o2'    # lands when the 25% ball row ends
    assert s2.ball_at('b1', 1.0)[1] == 'o2'


def test_lead_pass_meets_receiver_at_their_spot(court):
    tl = build(court,
               ('s1', 'o1', 'pass', 'P11', '[o2]', '10'),
               ('s1', 'o1', 'cut', 'P11', '[P15]', '90'),
               ('s1', 'o2', 'cut', 'D2', '[J3]', '100'),
               ('s1', 'b1', 'with_player', 'P11', '[o1]', '0'),
               ('s1', 'b1', 'passed_to', 'P11', '[o2]', '100'))
    plan = tl.phases[0]
    # The passer is already moving while the ball is in the air
    assert not close(plan.player_pos('o1', 0.5), court.pos('P11'))
    assert plan.ball_at('b1', 0.95)[1] is None
    assert plan.ball_at('b1', 1.0)[1] == 'o2'
    # The ball flies in a straight line to where 2 catches it
    pos, _ = plan.ball_at('b1', 0.5)
    start, end = plan.hand_pos('o1', 0.0), plan.hand_pos('o2', 1.0)
    assert close(pos, ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2))
    # The drawn pass arrow points at the catch spot
    seg = plan.segments['o1'][0]
    assert close(plan.target_positions(seg, court)[0], court.pos('J3'))


def test_ball_shot_lands_at_target(court):
    tl = build(court,
               ('s1', 'o1', 'shoot', 'K14', '[]', '0'),
               ('s1', 'b1', 'with_player', 'K14', '[o1]', '0'),
               ('s1', 'b1', 'shot', 'K14', '[E15]', '100'))
    pos, holder = tl.phases[0].ball_at('b1', 1.0)
    assert holder is None
    assert close(pos, court.pos('E15'))


def test_ball_absent_until_introduced(court):
    tl = build(court,
               ('s1', 'o1', 'wait', 'X11', '[]', '100'),
               ('s2', 'b1', 'with_player', 'X11', '[o1]', '100'))
    assert tl.phases[0].ball_at('b1', 0.5) == (None, None)
    assert tl.phases[1].ball_at('b1', 0.5)[1] == 'o1'
