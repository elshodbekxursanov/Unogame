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


def test_win():
    g = make()
    g.hands["p0"] = [{"c": g.color, "v": "3"}]
    g.play("p0", 0)
    assert g.winner == "p0"


def test_uno_catch():
    g = make(3)
    g.hands["p0"] = [{"c": g.color, "v": "3"}, {"c": g.color, "v": "4"}]
    g.play("p0", 0, uno=False)
    assert g.vulnerable == "p0"
    with pytest.raises(GameError):
        g.catch("p0")  # o'zini ushlab bo'lmaydi
    before = len(g.hands["p0"])
    g.catch("p2")
    assert len(g.hands["p0"]) == before + 2 and g.vulnerable is None
    with pytest.raises(GameError):
        g.catch("p2")


def test_uno_called_is_safe():
    g = make(3)
    g.hands["p0"] = [{"c": g.color, "v": "3"}, {"c": g.color, "v": "4"}]
    g.play("p0", 0, uno=True)
    assert g.vulnerable is None
    g = make(3)
    g.hands["p0"] = [{"c": g.color, "v": "3"}, {"c": g.color, "v": "4"}]
    g.play("p0", 0)
    g.say_uno("p0")  # kechikib aytdi, lekin ushlanmasdan oldin
    with pytest.raises(GameError):
        g.catch("p1")


def test_catch_window_closes_on_next_move():
    g = make(3)
    g.hands["p0"] = [{"c": g.color, "v": "3"}, {"c": g.color, "v": "4"}]
    g.play("p0", 0)
    g.hands["p1"] = [{"c": g.color, "v": "7"}] * 3
    g.play("p1", 0, uno=True)
    with pytest.raises(GameError):
        g.catch("p2")


def test_plus4_only_without_current_color():
    g = make()
    g.hands["p0"] = [{"c": "W", "v": "+4"}, {"c": g.color, "v": "1"}, {"c": "R", "v": "2"}]
    with pytest.raises(GameError):
        g.play("p0", 0, color="G")
    assert g.view("p0")["playable"][0] is False
    other = next(c for c in "RYGB" if c != g.color)
    g.hands["p0"] = [{"c": "W", "v": "+4"}, {"c": other, "v": "1"}, {"c": other, "v": "2"}]
    before = len(g.hands["p1"])
    g.play("p0", 0, color="G")
    assert len(g.hands["p1"]) == before + 4 and g.color == "G"


def test_auto_move_always_legal():
    for seed in range(30):
        g = make(4, seed)
        for _ in range(400):
            if g.winner:
                break
            g.auto_move(g.current)
        assert g.winner, seed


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
    make(8)
    with pytest.raises(GameError):
        make(9)
    g = make(6)
    g.hands["p0"] = [{"c": g.color, "v": "skip"}] * 3
    g.play("p0", 0)
    assert g.current == "p2"


def test_log_n_is_penalty_count_not_sequence():
    g = make(3)
    g.hands["p0"] = [{"c": g.color, "v": "5"}] * 3
    g.play("p0", 0)
    assert "n" not in g.log[-1] and g.log[-1]["seq"] >= 1
    g.hands["p1"] = [{"c": g.color, "v": "+2"}] * 3
    g.play("p1", 0)
    assert g.log[-1]["n"] == 2 and g.log[-1]["victim"] == "p2"


def test_eight_players_play():
    import pytest
    ids = [f"p{i}" for i in range(8)]
    g = Game(ids)
    assert all(len(g.hands[p]) == 7 for p in ids)
    with pytest.raises(GameError):
        Game([f"p{i}" for i in range(9)])
