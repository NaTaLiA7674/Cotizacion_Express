import pytest

from app.domain.calculator import AdditionalInput, LineInput, QuoteCalculationInput, calculate
from app.domain.errors import ValidationError
from app.domain.money import Money


def test_ac001_exact_calculation():
    result = calculate(
        QuoteCalculationInput(
            lines=[
                LineInput(
                    description="Instalación",
                    quantity=2,
                    unit_price=Money.from_string("100.00"),
                    discount_type="AMOUNT",
                    discount_value="20.00",
                    tax_rate="19.00",
                )
            ],
            global_discount="10.00",
        )
    )
    assert result.totals.subtotal.to_string() == "200.00"
    assert result.totals.line_discounts.to_string() == "20.00"
    assert result.totals.global_discount.to_string() == "18.00"
    assert result.totals.taxable_base.to_string() == "162.00"
    assert result.totals.taxes.to_string() == "30.78"
    assert result.totals.total.to_string() == "192.78"


def test_ac002_residual_goes_to_largest_base():
    result = calculate(
        QuoteCalculationInput(
            lines=[
                LineInput(description="A", quantity=1, unit_price=Money.from_string("33.33"), position=1),
                LineInput(description="B", quantity=1, unit_price=Money.from_string("33.33"), position=2),
                LineInput(description="C", quantity=1, unit_price=Money.from_string("33.34"), position=3),
            ],
            global_discount="10.00",
        )
    )
    shares = [line.global_discount_share.to_string() for line in result.lines]
    assert shares == ["3.33", "3.33", "3.34"]
    assert result.totals.total.to_string() == "90.00"


def test_ac003_taxed_and_untaxed_additionals():
    result = calculate(
        QuoteCalculationInput(
            lines=[LineInput(description="Servicio", quantity=1, unit_price=Money.from_string("100.00"))],
            additionals=[
                AdditionalInput(description="Envío", amount=Money.from_string("50.00"), taxable=True, tax_rate="19.00"),
                AdditionalInput(description="Empaque", amount=Money.from_string("20.00"), taxable=False),
            ],
        )
    )
    assert result.additionals[0].tax.to_string() == "9.50"
    assert result.additionals[1].tax.to_string() == "0.00"
    assert result.totals.total.to_string() == "179.50"


def test_ac001_half_up_rounding():
    result = calculate(
        QuoteCalculationInput(
            lines=[LineInput(description="A", quantity=1, unit_price=Money.from_string("1.005"), tax_rate="0.00")]
        )
    )
    assert result.totals.total.to_string() == "1.01"


def test_ac038_rejects_invalid_values():
    with pytest.raises(ValidationError):
        calculate(
            QuoteCalculationInput(
                lines=[LineInput(description="A", quantity=0, unit_price=Money.from_string("10.00"))]
            )
        )
    with pytest.raises(ValidationError):
        calculate(
            QuoteCalculationInput(
                lines=[
                    LineInput(
                        description="A",
                        quantity=1,
                        unit_price=Money.from_string("10.00"),
                        discount_type="AMOUNT",
                        discount_value="11.00",
                    )
                ]
            )
        )
    with pytest.raises(ValidationError):
        calculate(
            QuoteCalculationInput(
                lines=[LineInput(description="A", quantity=1, unit_price=Money.from_string("0.00"))],
                global_discount="10.00",
            )
        )
    with pytest.raises(ValidationError):
        Money.from_string(10.5)


def test_ac038_full_percent_keeps_only_additionals():
    result = calculate(
        QuoteCalculationInput(
            lines=[
                LineInput(
                    description="A",
                    quantity=1,
                    unit_price=Money.from_string("100.00"),
                    discount_type="PERCENT",
                    discount_value="100.00",
                    tax_rate="19.00",
                )
            ],
            additionals=[AdditionalInput(description="Envío", amount=Money.from_string("10.00"))],
        )
    )
    assert result.totals.total.to_string() == "10.00"
    assert result.totals.taxes.to_string() == "0.00"
