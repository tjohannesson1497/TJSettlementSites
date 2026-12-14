from datetime import date

from src.models import Settlement
from src.parse import find_amount, find_deadline, guess_company
from src.match import Profile, score


def test_deadline_prefers_claim_over_optout():
    text = ("Opt-out deadline is December 11, 2026. The deadline to file a claim "
            "is February 10, 2027. Final hearing February 17, 2027.")
    assert find_deadline(text) == date(2027, 2, 10)


def test_deadline_numeric():
    assert find_deadline("Claim Deadline 12/21/2026") == date(2026, 12, 21)


def test_deadline_none_when_unclear():
    assert find_deadline("The final approval hearing is on March 3, 2027.") is None


def test_amount_and_company():
    assert find_amount("$167.5M Visa Settlement") == "$167.5M"
    assert guess_company("$250M Apple Siri Class Action Settlement") == "Apple Siri"


def test_status_and_match():
    s = Settlement(title="Apple iPhone settlement", deadline=date(2026, 12, 21))
    assert s.status(today=date(2026, 12, 11)) == "closing_soon"
    assert s.status(today=date(2026, 12, 22)) == "expired"
    assert score(s, Profile(terms=["iphone"])).label == "Likely"
    assert score(s, Profile()).label == ""
