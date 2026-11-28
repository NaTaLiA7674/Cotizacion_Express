import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import create_app
from app.settings import get_settings

TARGET = ROOT / "docs" / "api" / "openapi.yaml"


def main() -> None:
    app = create_app(get_settings())
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(yaml.safe_dump(app.openapi(), sort_keys=False, allow_unicode=True), encoding="utf-8")


if __name__ == "__main__":
    main()
