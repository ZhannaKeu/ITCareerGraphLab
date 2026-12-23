"""The public provenance card shows a readable wording of the owner disclosure only while the
stored text is unchanged. Keep its source texts in step with DISCLOSURE."""
import re
from pathlib import Path

import pytest

from app.services.origins import DISCLOSURE

CARD = Path(__file__).resolve().parents[2] / "frontend" / "src" / "components" / "ProvenanceCard.tsx"


@pytest.mark.skipif(not CARD.exists(), reason="frontend sources are not available")
def test_card_wording_sources_match_disclosure():
    text = CARD.read_text(encoding="utf-8")
    sources = dict(re.findall(r"^ (\w+):\{source:'(.*?)',$", text, flags=re.M))
    expected = {k: v for k, v in DISCLOSURE.items() if isinstance(v, str) and k not in {"protocol", "declared_by"}}
    assert sources == expected
