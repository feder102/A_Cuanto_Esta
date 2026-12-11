"""scripts/check_indec_token.py: falla (y GitHub avisa por mail) cuando el token está por vencer."""
import base64
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_indec_token  # noqa: E402


def _token(days_left: int) -> str:
    exp = int((datetime.now(timezone.utc) + timedelta(days=days_left, hours=1)).timestamp())
    b64 = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{b64({'alg': 'HS256'})}.{b64({'exp': exp})}.firma"


def test_ok_when_the_token_has_plenty_of_time(capsys):
    assert check_indec_token.main(token=_token(200)) == 0
    assert "::error" not in capsys.readouterr().out


def test_fails_with_an_error_annotation_when_it_expires_within_30_days(capsys):
    assert check_indec_token.main(token=_token(20)) == 1
    out = capsys.readouterr().out
    assert "::error" in out and "20" in out


def test_boundary_is_30_days():
    assert check_indec_token.main(token=_token(30)) == 0
    assert check_indec_token.main(token=_token(29)) == 1


def test_fails_when_already_expired(capsys):
    assert check_indec_token.main(token=_token(-3)) == 1
    assert "venció" in capsys.readouterr().out.lower()


def test_fails_when_the_token_is_missing_or_unreadable(capsys):
    assert check_indec_token.main(token="") == 1
    assert check_indec_token.main(token="no-es-un-jwt") == 1
