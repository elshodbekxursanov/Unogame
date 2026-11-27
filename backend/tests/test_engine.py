import random
import pytest
from uno.engine import Game, GameError, build_deck


def make(n=3, seed=1):
    return Game([f"p{i}" for i in range(n)], rng=random.Random(seed))


def test_deck_size():
    assert len(build_deck()) == 108


def test_deal():
    g = make()
    assert all(len(h) == 7 for h in g.hands.values())
    assert g.top["v"].isdigit()


def test_wrong_turn():
    g = make()
    with pytest.raises(GameError):
        g.draw("p1")


def test_play_number_advances():
    g = make()
    g.hands["p0"] = [{"c": g.color, "v": "5"}, {"c": "R", "v": "1"}, {"c": "R", "v": "2"}]
    g.play("p0", 0, uno=False)
    assert g.current == "p1"


def test_skip_and_reverse_and_draw2():
    g = make(4)
    g.hands["p0"] = [{"c": g.color, "v": "skip"}] * 3
    g.play("p0", 0)
    assert g.current == "p2"
    g = make(4)
    g.hands["p0"] = [{"c": g.color, "v": "reverse"}] * 3
    g.play("p0", 0)
    assert g.current == "p3"
    g = make(4)
    g.hands["p0"] = [{"c": g.color, "v": "+2"}] * 3
    before = len(g.hands["p1"])
    g.play("p0", 0)
    assert len(g.hands["p1"]) == before + 2 and g.current == "p2"


def test_reverse_two_players_acts_as_skip():
    g = make(2)
    g.hands["p0"] = [{"c": g.color, "v": "reverse"}] * 3
    g.play("p0", 0)
    assert g.current == "p0"


def test_wild_needs_color():
    g = make()
    g.hands["p0"] = [{"c": "W", "v": "wild"}] * 3
    with pytest.raises(GameError):
        g.play("p0", 0)
    g.play("p0", 0, color="G")
    assert g.color == "G"


def test_uno_penalty_and_win():
    g = make()
    g.hands["p0"] = [{"c": g.color, "v": "3"}, {"c": g.color, "v": "4"}]
    g.play("p0", 0, uno=False)
    assert len(g.hands["p0"]) == 3
    g = make()
    g.hands["p0"] = [{"c": g.color, "v": "3"}]
    g.play("p0", 0)
    assert g.winner == "p0"


def test_draw_then_pass():
    g = make()
    g.hands["p0"] = [{"c": "W", "v": "wild"}]  # irrelevant
    g.draw_pile.append({"c": g.color, "v": "7"})
    g.draw("p0")
    assert g.drawn is not None and g.current == "p0"
    g.pass_turn("p0")
    assert g.current == "p1"


def test_reshuffle():
    g = make()
    g.discard = g.discard + g.draw_pile[:-3]
    g.draw_pile = g.draw_pile[-3:]
    for _ in range(10):
        g._take()


def test_player_limits():
    make(6)
    with pytest.raises(GameError):
        make(7)
    g = make(6)
    g.hands["p0"] = [{"c": g.color, "v": "skip"}] * 3
    g.play("p0", 0)
    assert g.current == "p2"
