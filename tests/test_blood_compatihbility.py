import pytest
from organ_match import COMPATIBILITY, compatible_donor_groups


class TestCompatibilityMatrix:
    def test_o_neg_recipient_only_o_neg(self):
        assert compatible_donor_groups("O-") == ["O-"]

    def test_ab_pos_recipient_accepts_all(self):
        assert set(compatible_donor_groups("AB+")) == set(COMPATIBILITY.keys())

    def test_o_pos_recipient(self):
        assert set(compatible_donor_groups("O+")) == {"O-", "O+"}

    def test_a_pos_recipient(self):
        assert set(compatible_donor_groups("A+")) == {"O-", "O+", "A-", "A+"}

    def test_ab_neg_recipient(self):
        assert set(compatible_donor_groups("AB-")) == {"O-", "A-", "B-", "AB-"}

    @pytest.mark.parametrize("bg", list(COMPATIBILITY.keys()))
    def test_self_compatible(self, bg):
        # donors can always donate to their own group
        assert bg in COMPATIBILITY[bg]