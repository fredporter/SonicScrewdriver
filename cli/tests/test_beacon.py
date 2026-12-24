"""Beacon read-only portal."""
import json
import threading
import urllib.error
import urllib.request

from sonic.lib.beacon import collection_index, make_server


def _serve(root):
    server = make_server(root, port=0)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def test_beacon_index_health_doc_and_traversal(tmp_path):
    (tmp_path / "hello.md").write_text("# Hello Beacon\nbody\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.md").write_text("# Deep\n")
    (tmp_path / "secret.txt").write_text("nope")
    assert {d["title"] for d in collection_index(tmp_path)} == {"Hello Beacon", "Deep"}
    server, base = _serve(tmp_path)
    try:
        health = json.loads(urllib.request.urlopen(base + "/health").read())
        assert health["status"] == "ok" and health["documents"] == 2
        index = urllib.request.urlopen(base + "/").read().decode()
        assert "Hello Beacon" in index
        doc = urllib.request.urlopen(base + "/doc/hello.md").read().decode()
        assert "body" in doc
        for bad in ("/doc/../secret.txt", "/doc/%2e%2e/secret.txt", "/doc/secret.txt"):
            try:
                urllib.request.urlopen(base + bad)
                raise AssertionError(f"{bad} should be refused")
            except urllib.error.HTTPError as e:
                assert e.code in (403, 404)
        req = urllib.request.Request(base + "/doc/hello.md", data=b"x", method="POST")
        try:
            urllib.request.urlopen(req)
            raise AssertionError("POST should be refused")
        except urllib.error.HTTPError as e:
            assert e.code == 405
    finally:
        server.shutdown()
