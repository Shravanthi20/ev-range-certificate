"""Overlapping trips: with the rule h - m, the certificate is lost only after a miss on a trip with the largest margin, whatever the other outcomes. The published rule (m ignored) does not have this property."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fleet_rule as F

H = F.Spare(800)


def test_theorem():
    assert sum(F.adversary(H, s, F.level)[0] for s in range(300)) == 0


def test_published_rule_is_exposed():
    assert sum(F.adversary(H, s, lambda h, m: F.level(h))[0] for s in range(60)) > 0


def test_one_trip_at_a_time_is_unchanged():
    assert all(F.level(h) == F.level(h, 0) for h in range(-1, 9)) and F.level(3, 3) == F.LOW and F.level(9, 1) == F.HIGH
