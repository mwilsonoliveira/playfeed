"""Minimal bounded libSQL Hrana v2 adapter for the queries used by Playfeed.

Protocol: https://github.com/tursodatabase/libsql/blob/main/docs/HTTP_V2_SPEC.md
A connection owns one stream; no implicit retry of mutations or token logging.
"""
from collections.abc import Mapping
from contextlib import suppress
from urllib.parse import urlsplit

import httpx


class TursoError(RuntimeError):
    pass


def cloud_url(value: str) -> str:
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        if (parsed.scheme in ("libsql", "https") and host.endswith(".turso.io")
                and parsed.username is None and parsed.password is None
                and parsed.port in (None, 443) and parsed.path in ("", "/")
                and not parsed.query and not parsed.fragment):
            return f"https://{host}"
    except ValueError:
        pass
    raise ValueError("Expected a TLS-enabled Turso Cloud database URL")


def encode(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(int(value))}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    if isinstance(value, str):
        return {"type": "text", "value": value}
    raise TypeError("Unsupported SQL parameter")


def decode(value):
    kind = value["type"]
    if kind == "null":
        return None
    if kind == "integer":
        return int(value["value"])
    if kind == "float":
        return float(value["value"])
    if kind == "text":
        return str(value["value"])
    raise TursoError("Unsupported SQL result")


class Row(Mapping):
    def __init__(self, cols, values):
        self._values = values
        self._data = dict(zip(cols, values, strict=True))

    def __getitem__(self, key):
        return self._values[key] if isinstance(key, int) else self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)


class Cursor:
    def __init__(self, result):
        cols = [col["name"] for col in result["cols"]]
        self._rows = [Row(cols, [decode(v) for v in row]) for row in result["rows"]]
        self.rowcount = int(result["affected_row_count"])

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows

    def __iter__(self):
        return iter(self.fetchall())


class TursoConnection:
    def __init__(self, url: str, token: str, client: httpx.Client | None = None):
        self.url = cloud_url(url)
        self.token = token
        self.baton = None
        self.in_transaction = False
        self.client = client or httpx.Client(timeout=15, follow_redirects=False)
        self.owns_client = client is None

    def _pipeline(self, requests):
        try:
            result = self.client.post(
                self.url + "/v2/pipeline",
                headers={"Authorization": "Bearer " + self.token},
                json={"baton": self.baton, "requests": requests},
                follow_redirects=False, timeout=15,
            )
            result.raise_for_status()
            data = result.json()
            self.baton = data["baton"]
            if data.get("base_url"):
                self.url = cloud_url(data["base_url"])
            responses = data["results"]
            if len(responses) != len(requests) or any(r["type"] != "ok" for r in responses):
                raise TursoError("Remote SQL statement failed")
            return [r["response"] for r in responses]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            # HTTP diagnostics can contain credentials or SQL values. Don't chain or print them.
            raise TursoError("Remote database request failed") from None

    @staticmethod
    def _request(sql, params=()):
        stmt = {"sql": sql}
        if isinstance(params, Mapping):
            stmt["named_args"] = [{"name": key, "value": encode(value)} for key, value in params.items()]
        else:
            stmt["args"] = [encode(value) for value in params]
        return {"type": "execute", "stmt": stmt}

    def execute(self, sql, params=()):
        # Track BEGIN before sending: a partial failure must still attempt rollback.
        if sql.strip().upper().startswith("BEGIN"):
            self.in_transaction = True
        response = self._pipeline([self._request(sql, params)])[0]
        if sql.strip().upper() in ("COMMIT", "ROLLBACK"):
            self.in_transaction = False
        return Cursor(response["result"])

    def execute_many(self, statements):
        # The HTTP protocol executes all requests even on a SQL error; callers wrap mutations
        # in an explicit transaction and check every result before COMMIT.
        results = []
        for start in range(0, len(statements), 100):
            responses = self._pipeline([self._request(sql, args) for sql, args in statements[start:start+100]])
            results.extend(Cursor(response["result"]) for response in responses)
        return results

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if self.in_transaction:
                if exc_type is None:
                    self.execute("COMMIT")
                else:
                    with suppress(TursoError):
                        self.execute("ROLLBACK")
        finally:
            # Closing a stream releases any open transaction, even after an ambiguous failure.
            if self.baton is not None:
                with suppress(TursoError):
                    self._pipeline([{"type": "close"}])
            if self.owns_client:
                self.client.close()
