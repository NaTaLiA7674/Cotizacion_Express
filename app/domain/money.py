from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.domain.errors import ValidationError

CENT = Decimal("0.01")
ONE = Decimal("1")


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str = "COP"

    def __post_init__(self) -> None:
        if isinstance(self.amount, float):
            raise ValidationError("El dinero no puede usar float")
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))
        if self.amount < 0:
            raise ValidationError("El dinero no puede ser negativo")
        object.__setattr__(self, "amount", self.amount.quantize(CENT, rounding=ROUND_HALF_UP))

    @classmethod
    def from_string(cls, value: str | int | Decimal, currency: str = "COP") -> "Money":
        if isinstance(value, float):
            raise ValidationError("El dinero no puede usar float")
        try:
            amount = value if isinstance(value, Decimal) else Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValidationError("Monto inválido") from None
        return cls(amount, currency)

    @classmethod
    def from_cents(cls, cents: int, currency: str = "COP") -> "Money":
        if isinstance(cents, bool) or not isinstance(cents, int):
            raise ValidationError("Los centavos deben ser enteros")
        return cls(Decimal(cents) / Decimal(100), currency)

    def to_cents(self) -> int:
        return int((self.amount * Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    def to_string(self) -> str:
        return f"{self.amount:.2f}"

    def __add__(self, other: "Money") -> "Money":
        self._assert_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._assert_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def __mul__(self, factor: Decimal | int) -> "Money":
        if isinstance(factor, float):
            raise ValidationError("El dinero no puede usar float")
        return Money(self.amount * Decimal(factor), self.currency)

    def _assert_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValidationError("Las monedas no coinciden")


def rate_from_string(value: str | int | Decimal) -> int:
    if isinstance(value, float):
        raise ValidationError("Los porcentajes no pueden usar float")
    try:
        rate = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValidationError("Porcentaje inválido") from None
    if rate < 0 or rate > 100:
        raise ValidationError("El porcentaje debe estar entre 0 y 100")
    return int((rate * Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def rate_to_string(basis_points: int) -> str:
    if isinstance(basis_points, bool) or not isinstance(basis_points, int):
        raise ValidationError("Los basis points deben ser enteros")
    return f"{(Decimal(basis_points) / Decimal(100)):.2f}"


ZERO = Money(Decimal("0"))
