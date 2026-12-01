import json
from dataclasses import asdict, dataclass, field
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from app.domain.errors import ValidationError
from app.domain.money import CENT, ZERO, Money, rate_from_string

TEN_THOUSAND = Decimal(10000)


@dataclass
class LineInput:
    description: str
    quantity: int
    unit_price: Money
    discount_type: str = "PERCENT"
    discount_value: str | int | Decimal = 0
    tax_rate: str | int | Decimal = 0
    unit: str = "unidad"
    catalog_item_id: str | None = None
    position: int = 1


@dataclass
class AdditionalInput:
    description: str
    amount: Money
    taxable: bool = False
    tax_rate: str | int | Decimal = 0
    kind: str = "OTRO"
    unit: str = "unidad"
    position: int = 1


@dataclass
class QuoteCalculationInput:
    lines: list[LineInput]
    additionals: list[AdditionalInput] = field(default_factory=list)
    global_discount: str | int | Decimal = 0


@dataclass
class LineResult:
    description: str
    unit: str
    quantity: int
    unit_price: Money
    discount_type: str
    discount_value: str
    tax_rate_bp: int
    line_base: Money
    line_discount: Money
    global_discount_share: Money
    line_tax: Money
    line_total: Money
    taxable_base: Money
    catalog_item_id: str | None
    position: int


@dataclass
class AdditionalResult:
    description: str
    kind: str
    unit: str
    amount: Money
    taxable: bool
    tax_rate_bp: int
    tax: Money
    total: Money
    position: int


@dataclass
class Totals:
    subtotal: Money
    line_discounts: Money
    global_discount: Money
    taxable_base: Money
    taxes: Money
    total: Money


@dataclass
class QuoteCalculationResult:
    lines: list[LineResult]
    additionals: list[AdditionalResult]
    totals: Totals
    payload_json: str


def _percent(value: Money, basis_points: int) -> Money:
    return Money((value.amount * Decimal(basis_points) / TEN_THOUSAND).quantize(CENT, rounding=ROUND_HALF_UP))


def _validate_rate(basis_points: int, field_name: str) -> None:
    if basis_points < 0 or basis_points > 10000:
        raise ValidationError(f"{field_name} debe estar entre 0 y 100", field=field_name, code="INVALID_RATE")


def calculate(data: QuoteCalculationInput) -> QuoteCalculationResult:
    if not data.lines:
        raise ValidationError("La cotización debe tener al menos una línea")

    prepared = []
    for index, line in enumerate(data.lines, start=1):
        if isinstance(line.quantity, bool) or not isinstance(line.quantity, int) or line.quantity <= 0:
            raise ValidationError("quantity debe ser un entero mayor que cero", field="lines.quantity", code="INVALID_QUANTITY")
        if line.discount_type not in ("PERCENT", "AMOUNT"):
            raise ValidationError("discount_type debe ser PERCENT o AMOUNT", field="lines.discount_type", code="INVALID_DISCOUNT_TYPE")
        if line.unit_price.to_cents() < 0:
            raise ValidationError("unit_price no puede ser negativo", field="lines.unit_price", code="INVALID_PRICE")
        tax_rate_bp = rate_from_string(line.tax_rate)
        _validate_rate(tax_rate_bp, "lines.tax_rate")
        base = line.unit_price * line.quantity
        if line.discount_type == "PERCENT":
            discount_bp = rate_from_string(line.discount_value)
            _validate_rate(discount_bp, "lines.discount")
            discount = _percent(base, discount_bp)
            discount_label = f"{discount_bp / 100:.2f}"
        else:
            discount_amount = Money.from_string(line.discount_value)
            if discount_amount.to_cents() > base.to_cents():
                raise ValidationError("El descuento de línea no puede superar la base", field="lines.discount", code="DISCOUNT_EXCEEDS_BASE")
            discount = discount_amount
            discount_label = discount.to_string()
        taxable_base = base - discount
        prepared.append(
            {
                "input": line,
                "base": base,
                "discount": discount,
                "taxable_base": taxable_base,
                "tax_rate_bp": tax_rate_bp,
                "discount_label": discount_label,
                "position": line.position or index,
            }
        )

    global_bp = rate_from_string(data.global_discount)
    _validate_rate(global_bp, "global_discount")
    net_cents = sum(item["taxable_base"].to_cents() for item in prepared)
    global_total = Money.from_cents(int((Decimal(net_cents) * global_bp / TEN_THOUSAND).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))
    if global_bp > 0 and net_cents == 0:
        raise ValidationError("No se admite descuento global cuando la base neta es cero", field="global_discount", code="GLOBAL_DISCOUNT_ZERO_BASE")

    global_cents = global_total.to_cents()
    shares = [0] * len(prepared)
    if global_cents:
        for index, item in enumerate(prepared):
            base_cents = item["taxable_base"].to_cents()
            if base_cents > 0:
                shares[index] = (global_cents * base_cents) // net_cents
        residual = global_cents - sum(shares)
        if residual:
            winner = max(
                (index for index, item in enumerate(prepared) if item["taxable_base"].to_cents() > 0),
                key=lambda index: (prepared[index]["taxable_base"].to_cents(), -prepared[index]["position"]),
            )
            shares[winner] += residual

    line_results = []
    for index, item in enumerate(prepared):
        source: LineInput = item["input"]
        share = Money.from_cents(shares[index])
        taxable_after = item["taxable_base"] - share
        tax = _percent(taxable_after, item["tax_rate_bp"])
        line_total = taxable_after + tax
        line_results.append(
            LineResult(
                description=source.description,
                unit=source.unit,
                quantity=source.quantity,
                unit_price=source.unit_price,
                discount_type=source.discount_type,
                discount_value=item["discount_label"],
                tax_rate_bp=item["tax_rate_bp"],
                line_base=item["base"],
                line_discount=item["discount"],
                global_discount_share=share,
                line_tax=tax,
                line_total=line_total,
                taxable_base=taxable_after,
                catalog_item_id=source.catalog_item_id,
                position=item["position"],
            )
        )

    additionals = []
    for index, item in enumerate(data.additionals, start=1):
        rate_bp = rate_from_string(item.tax_rate) if item.taxable else 0
        _validate_rate(rate_bp, "additional_charges.tax_rate")
        if item.amount.to_cents() < 0:
            raise ValidationError("El adicional no puede ser negativo", field="additional_charges.amount", code="INVALID_ADDITIONAL")
        if not item.taxable and rate_from_string(item.tax_rate) != 0:
            raise ValidationError("Un adicional no gravado no puede tener impuesto", field="additional_charges.tax_rate", code="INVALID_ADDITIONAL_TAX")
        tax = _percent(item.amount, rate_bp)
        additionals.append(
            AdditionalResult(
                description=item.description,
                kind=item.kind,
                unit=item.unit,
                amount=item.amount,
                taxable=item.taxable,
                tax_rate_bp=rate_bp,
                tax=tax,
                total=item.amount + tax,
                position=item.position or index,
            )
        )

    subtotal = sum((result.line_base for result in line_results), ZERO)
    line_discounts = sum((result.line_discount for result in line_results), ZERO)
    taxable_base = sum((result.taxable_base for result in line_results), ZERO)
    taxes = sum((result.line_tax for result in line_results), ZERO) + sum(
        (result.tax for result in additionals), ZERO
    )
    total = sum((result.line_total for result in line_results), ZERO) + sum(
        (result.total for result in additionals), ZERO
    )
    if total.to_cents() < 0:
        raise ValidationError("El total no puede ser negativo", field="total", code="NEGATIVE_TOTAL")
    totals = Totals(
        subtotal=subtotal,
        line_discounts=line_discounts,
        global_discount=global_total,
        taxable_base=taxable_base,
        taxes=taxes,
        total=total,
    )

    payload = {
        "lines": [
            {
                "catalog_item_id": result.catalog_item_id,
                "description": result.description,
                "unit": result.unit,
                "quantity": result.quantity,
                "unit_price": result.unit_price.to_string(),
                "discount_type": result.discount_type,
                "discount_value": result.discount_value,
                "tax_rate": f"{result.tax_rate_bp / 100:.2f}",
                "line_base": result.line_base.to_string(),
                "line_discount": result.line_discount.to_string(),
                "global_discount_share": result.global_discount_share.to_string(),
                "taxable_base": result.taxable_base.to_string(),
                "line_tax": result.line_tax.to_string(),
                "line_total": result.line_total.to_string(),
                "position": result.position,
            }
            for result in line_results
        ],
        "additionals": [
            {
                "kind": result.kind,
                "description": result.description,
                "unit": result.unit,
                "amount": result.amount.to_string(),
                "taxable": result.taxable,
                "tax_rate": f"{result.tax_rate_bp / 100:.2f}",
                "tax": result.tax.to_string(),
                "total": result.total.to_string(),
                "position": result.position,
            }
            for result in additionals
        ],
        "totals": {
            "subtotal": subtotal.to_string(),
            "line_discounts": line_discounts.to_string(),
            "global_discount": global_total.to_string(),
            "taxable_base": taxable_base.to_string(),
            "taxes": taxes.to_string(),
            "total": total.to_string(),
        },
        "global_discount": {"type": "PERCENT", "value_bp": global_bp},
    }
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return QuoteCalculationResult(line_results, additionals, totals, serialized)


def zero_currency(currency: str = "COP") -> Money:
    return Money(Decimal("0"), currency)
