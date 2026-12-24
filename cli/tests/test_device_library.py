import json
from click.testing import CliRunner
from sonic.commands.library import library
def test_catalogue_json_schema():
    r=CliRunner().invoke(library,["catalogue","--json"])
    assert r.exit_code==0, r.output
    d=json.loads(r.output)
    assert d["schema"]=="sonic.device-library/1" and d["verified"] is False
    assert d["count"]==len(d["devices"])
