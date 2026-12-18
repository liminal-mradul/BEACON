import pytest
from utils import (
    validate_blood_group, simple_hash, safe_int, safe_float,
    BLOOD_GROUPS, TIER_RANK, TIER_WINDOW,
)


class TestValidateBloodGroup:
    @pytest.mark.parametrize("bg", BLOOD_GROUPS)
    def test_all_valid(self, bg):
        assert validate_blood_group(bg) is True

    @pytest.mark.parametrize("bg", ["o+", "a-", " ab+ ", "O+ ", " b-"])
    def test_case_and_whitespace_tolerated(self, bg):
        assert validate_blood_group(bg) is True

    @pytest.mark.parametrize("bg", ["Z+", "O", "AB", "", "OO", "O +", "O++"])
    def test_invalid_rejected(self, bg):
        assert validate_blood_group(bg) is False


class TestSimpleHash:
    def test_deterministic(self):
        assert simple_hash("hunter2") == simple_hash("hunter2")

    def test_different_inputs_differ(self):
        assert simple_hash("abc") != simple_hash("abd")

    def test_length_is_8(self):
        for pw in ["", "a", "hunter2", "x" * 500, "日本語パスワード"]:
            assert len(simple_hash(pw)) == 8

    def test_charset(self):
        allowed = set("ABCDEFGHJKLMNPQRSTUVWXYZ23456789")
        h = simple_hash("hunter2")
        assert set(h) <= allowed

    def test_salt_changes_output(self):
        assert simple_hash("hunter2", salt="a") != simple_hash("hunter2", salt="b")


class TestSafeInt:
    def test_valid(self, monkeypatch):
        monkeypatch.setattr("builtins.input", lambda _="": "5")
        assert safe_int(">") == 5

    def test_out_of_range_reprompts(self, monkeypatch):
        seq = iter(["0", "11", "7"])
        monkeypatch.setattr("builtins.input", lambda _="": next(seq))
        assert safe_int(">", 1, 10) == 7

    def test_non_integer_reprompts(self, monkeypatch):
        seq = iter(["abc", "4"])
        monkeypatch.setattr("builtins.input", lambda _="": next(seq))
        assert safe_int(">") == 4

    def test_boundary_values_accepted(self, monkeypatch):
        monkeypatch.setattr("builtins.input", lambda _="": "1")
        assert safe_int(">", 1, 10) == 1
        monkeypatch.setattr("builtins.input", lambda _="": "10")
        assert safe_int(">", 1, 10) == 10


class TestSafeFloat:
    def test_valid(self, monkeypatch):
        monkeypatch.setattr("builtins.input", lambda _="": "3.14")
        assert safe_float(">") == pytest.approx(3.14)

    def test_invalid_then_valid(self, monkeypatch):
        seq = iter(["nope", "2.5"])
        monkeypatch.setattr("builtins.input", lambda _="": next(seq))
        assert safe_float(">") == pytest.approx(2.5)


class TestConstants:
    def test_tier_rank_has_all_tiers(self):
        assert set(TIER_RANK.keys()) == {"Critical", "Urgent", "Routine"}

    def test_tier_window_has_all_tiers(self):
        assert set(TIER_WINDOW.keys()) == {"Critical", "Urgent", "Routine"}

    def test_tier_windows_increasing(self):
        assert TIER_WINDOW["Critical"] < TIER_WINDOW["Urgent"] < TIER_WINDOW["Routine"]