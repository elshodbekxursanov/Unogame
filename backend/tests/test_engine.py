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


def hand_of(g, pid, cards):
    g.hands[pid] = [dict(c) for c in cards]


def test_play_multiple_same_number():
    g = make(3)
    col = g.color
    other = next(c for c in "RYGB" if c != col)
    hand_of(g, "p0", [{"c": col, "v": "7"}, {"c": other, "v": "7"}, {"c": "R", "v": "7"}, {"c": "G", "v": "2"}])
    g.top["v"] = "7"                                            # ustki karta ham "7" bo'lsin: rangi farq qilsa ham mos
    n_discard = len(g.discard)
    g.play("p0", 1, None, False, [0, 2])                        # 3 ta "7" bir yurishda; oxirgisi (index=1) ustiga tushadi
    assert len(g.hands["p0"]) == 1 and len(g.discard) == n_discard + 3
    assert g.top["c"] == other and g.color == other and g.current == "p1"
    assert g.log[-1]["count"] == 3


def test_play_multiple_draw_cards_stack():
    g = make(4)
    hand_of(g, "p0", [{"c": g.color, "v": "+2"}, {"c": "R", "v": "+2"}, {"c": "B", "v": "+2"}, {"c": "Y", "v": "1"}])
    before = len(g.hands["p1"])
    g.play("p0", 0, None, False, [1, 2])                        # 3 ta +2 = 6 karta
    assert len(g.hands["p1"]) == before + 6 and g.current == "p2"
    g = make(4)
    c = g.color
    hand_of(g, "p0", [{"c": "W", "v": "+4"}, {"c": "W", "v": "+4"}, {"c": "W", "v": "+4"}, {"c": "Y" if c != "Y" else "B", "v": "1"}])
    g.hands["p0"][3]["c"] = "R" if c != "R" else "G"             # hozirgi rangdagi karta yo'q: +4 mumkin
    before = len(g.hands["p1"])
    g.play("p0", 0, "G", False, [1, 2])                          # 3 ta +4 = 12 karta
    assert len(g.hands["p1"]) == before + 12 and g.color == "G"


def test_play_multiple_skip_and_reverse():
    g = make(5)
    hand_of(g, "p0", [{"c": g.color, "v": "skip"}, {"c": "R", "v": "skip"}, {"c": "B", "v": "1"}])
    g.play("p0", 0, None, False, [1])                            # 2 ta skip: p1 va p2 o'tkaziladi
    assert g.current == "p3"
    g = make(5)
    hand_of(g, "p0", [{"c": g.color, "v": "reverse"}, {"c": "R", "v": "reverse"}, {"c": "B", "v": "1"}])
    g.play("p0", 0, None, False, [1])                            # 2 ta reverse: yo'nalish o'zgarmaydi
    assert g.direction == 1 and g.current == "p1"
    g = make(5)
    hand_of(g, "p0", [{"c": g.color, "v": "reverse"}, {"c": "R", "v": "reverse"}, {"c": "G", "v": "reverse"}, {"c": "B", "v": "1"}])
    g.play("p0", 0, None, False, [1, 2])                         # 3 ta reverse: bir marta o'zgaradi
    assert g.direction == -1 and g.current == "p4"


def test_play_multiple_validation_and_win():
    g = make(3)
    col = g.color
    hand_of(g, "p0", [{"c": col, "v": "5"}, {"c": col, "v": "6"}, {"c": "R", "v": "9"}])
    with pytest.raises(GameError):
        g.play("p0", 0, None, False, [1])                        # qiymatlari har xil
    with pytest.raises(GameError):
        g.play("p0", 0, None, False, [0])                        # o'zi bilan takror
    with pytest.raises(GameError):
        g.play("p0", 0, None, False, [7])                        # noto'g'ri indeks
    hand_of(g, "p0", [{"c": col, "v": "4"}, {"c": "Y" if col != "Y" else "B", "v": "4"}])
    g.play("p0", 0, None, False, [1])                            # hamma kartani birdan tashlab yutdi
    assert g.winner == "p0"
    # tortilgan karta bilan birga tashlab bo'lmaydi
    g = make(3)
    c = {"c": g.color, "v": "3"}
    g.hands["p0"] = [dict(c), dict(c), {"c": "R", "v": "9"}]
    g.drawn = g.hands["p0"][0]
    with pytest.raises(GameError):
        g.play("p0", 0, None, False, [1])


def test_group_of_same_value_playable_without_matching_top():
    g = make(3)
    g.top["v"] = "6"
    c1, c2, c3 = [x for x in "RYGB" if x != g.color][:3]
    hand_of(g, "p0", [{"c": c1, "v": "2"}, {"c": c2, "v": "2"}, {"c": c3, "v": "2"}, {"c": "G", "v": "9"}])
    g.play("p0", 1, None, False, [0, 2])                         # ranglari har xil 3 ta "2": ustki kartaga mos bo'lmasa ham tushadi
    assert len(g.hands["p0"]) == 1 and g.top["c"] == c2 and g.color == c2 and g.current == "p1"
    # bitta mos kelmaydigan karta hamon tashlanmaydi
    g = make(3)
    g.top["v"] = "6"
    c1 = [x for x in "RYGB" if x != g.color][0]
    hand_of(g, "p0", [{"c": c1, "v": "2"}, {"c": "G", "v": "9"}])
    with pytest.raises(GameError):
        g.play("p0", 0)


def test_ranked_game_continues_until_one_player_left():
    g = Game([f"p{i}" for i in range(4)], rng=random.Random(2), ranked=True)
    # p0 hammasini tashlab 1-o'rinni oladi: o'yin tugamaydi
    hand_of(g, "p0", [{"c": g.color, "v": "5"}])
    g.play("p0", 0)
    assert g.winner is None and g.out == ["p0"] and g.log[-1]["place"] == 1
    assert g.current == "p1"                                   # navbat keyingi o'yinchiga
    # p1 ham tugatadi: 2-o'rin
    hand_of(g, "p1", [{"c": g.color, "v": "7"}])
    g.top["v"] = "7"
    g.play("p1", 0)
    assert g.out == ["p0", "p1"] and g.winner is None and g.current == "p2"
    # navbat p0 va p1 ni o'tkazib yuboradi
    g.draw("p2") if not any(g.playable(c) for c in g.hands["p2"]) else None
    while g.current == "p2":
        g.pass_turn("p2") if g.drawn is not None else g.auto_move("p2")
    assert g.current == "p3"
    g.direction = 1
    g.turn = g.players.index("p3")
    nxt = g.players[g._next()]
    assert nxt == "p2"                                          # p0, p1 chiqib ketgan: p3 dan keyin p2
    # p2 ham tugatsa, p3 oxirgi o'rinda qoladi va o'yin tugaydi
    g.turn = g.players.index("p2")
    hand_of(g, "p2", [{"c": g.color, "v": "3"}])
    g.top["v"] = "3"
    g.play("p2", 0)
    assert g.winner == "p0" and g.placing == ["p0", "p1", "p2", "p3"]


def test_ranked_draw_cards_apply_when_finishing():
    g = Game([f"p{i}" for i in range(3)], rng=random.Random(3), ranked=True)
    hand_of(g, "p0", [{"c": g.color, "v": "+2"}])
    before = len(g.hands["p1"])
    g.play("p0", 0)
    assert g.out == ["p0"] and len(g.hands["p1"]) == before + 2 and g.current == "p2"   # +2 ta'siri o'tadi, p1 o'tkaziladi


def test_single_winner_mode_unchanged():
    g = make(3)
    hand_of(g, "p0", [{"c": g.color, "v": "5"}])
    g.play("p0", 0)
    assert g.winner == "p0" and g.placing == ["p0"]
