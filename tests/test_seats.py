"""Seat configuration (T-14.1.1): validation, labels, presets, toggle and
resize. Pure Python - no pygame, no display."""

from durak_ui.seats import AI, HUMAN, MAX_SEATS, MIN_SEATS, SeatConfig


def test_presets():
    cfg = SeatConfig.one_human(4)
    assert cfg.kinds == [HUMAN, AI, AI, AI]
    assert cfg.humans == [0]
    assert cfg.seats == 4
    all_human = SeatConfig.all_human(2)
    assert all_human.kinds == [HUMAN, HUMAN]
    assert all_human.humans == [0, 1]


def test_problem_validation():
    assert SeatConfig.one_human(4).problem() is None
    assert SeatConfig([HUMAN]).problem() is not None      # too few seats
    assert SeatConfig([AI] * 8).problem() is not None     # no human
    assert SeatConfig([HUMAN] + [AI] * 8).problem() is not None   # nine seats
    assert SeatConfig.all_human(MAX_SEATS).problem() is None
    assert SeatConfig.all_human(MIN_SEATS).problem() is None


def test_labels():
    assert SeatConfig.one_human(3).labels() == ["You", "AI 1", "AI 2"]
    assert SeatConfig([HUMAN, HUMAN, AI]).labels() == ["Player 1", "Player 2", "AI 1"]


def test_toggle_and_resize():
    cfg = SeatConfig.one_human(2)
    cfg.toggle(1)
    assert cfg.kinds == [HUMAN, HUMAN]
    cfg.resize(5)
    assert cfg.seats == 5
    assert cfg.kinds == [HUMAN, HUMAN, AI, AI, AI]   # grown seats are AI
    cfg.resize(3)
    assert cfg.kinds == [HUMAN, HUMAN, AI]
    cfg.resize(1)
    assert cfg.seats == MIN_SEATS                    # clamped at the bottom
    cfg.resize(99)
    assert cfg.seats == MAX_SEATS                    # clamped at the top


def test_toggle_can_leave_no_human():
    cfg = SeatConfig.one_human(2)
    cfg.toggle(0)
    assert cfg.problem() is not None