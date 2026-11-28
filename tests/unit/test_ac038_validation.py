import pytest

from app.domain.errors import ValidationError
from app.domain.money import Money, rate_from_string, rate_to_string


def test_ac038_rate_conversion():
    assert rate_from_string("15.00") == 1500
    assert rate_to_string(1500) == "15.00"
    with pytest.raises(ValidationError):
        rate_from_string("100.01")
    with pytest.raises(ValidationError):
        rate_from_string(12.5)


def test_ac038_money_rejects_negative_and_float():
    with pytest.raises(ValidationError):
        Money.from_string("-1.00")
    with pytest.raises(ValidationError):
        Money.from_cents(10.5)
