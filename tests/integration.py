"""Run from an isolated Python process with the n8n CLI on PATH."""

import os, subprocess, tempfile, threading, uuid
from pathlib import Path

source = next((Path(__file__).resolve().parents[1] / "workflow").glob("*.json"))
from http.server import HTTPServer, BaseHTTPRequestHandler
import json

db = {"dentist": [], "gym": []}


class Handler(BaseHTTPRequestHandler):
    def answer(self, obj, status=200):
        self.send_response(status)
        self.send_header(
            "Content-Type", "text/plain" if isinstance(obj, str) else "application/json"
        )
        self.end_headers()
        self.wfile.write((obj if isinstance(obj, str) else json.dumps(obj)).encode())

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        _, cat, action = self.path.split("/")
        if action == "rows":
            row = json.loads(data)
            db[cat].append(row)
            return self.answer(row)
        assert b"around.origin" in data
        tags = [
            dict(
                name="Sample A",
                phone="+91 00000-00001",
                website="alpha.test/",
                **{"addr:full": "Test Street, Test City"},
            ),
            dict(name="Sample A duplicate", phone="0000000001"),
            dict(name="Sample B", website="beta.test"),
            dict(
                name="Sample C",
                phone="0000000003",
                email="desk@c.test",
                website="charlie.test",
            ),
            dict(name="Sample D", website="offline.test"),
            dict(name="Sample E"),
            dict(name="Sample B duplicate", website="www.beta.test/path"),
        ]
        self.answer(
            dict(
                elements=[dict(id=1)]
                + [dict(id=i + 2, tags=t) for i, t in enumerate(tags)]
            )
        )

    def do_GET(self):
        _, cat, route, *rest = self.path.split("/")
        if route == "rows":
            return self.answer(db[cat] or [{}])
        if route == "alpha.test":
            return self.answer("info@example.com benutzer@domain.com hello@alpha.test")
        if route == "beta.test":
            return self.answer(
                "desk@beta.test" if rest == ["contact"] else "image@2x.png"
            )
        self.answer("Unavailable", 503)


def main():
    with tempfile.TemporaryDirectory() as temp, HTTPServer(
        ("127.0.0.1", 0), Handler
    ) as server:
        port = server.server_port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("N8N_", "DB_", "QUEUE_", "EXECUTIONS_"))
        }
        env.update(
            N8N_USER_FOLDER=temp,
            N8N_DIAGNOSTICS_ENABLED="false",
            N8N_VERSION_NOTIFICATIONS_ENABLED="false",
            NO_PROXY="127.0.0.1,localhost",
            no_proxy="127.0.0.1,localhost",
        )

        def cli(*args):
            result = subprocess.run(
                ["n8n", *args],
                cwd=temp,
                env=env,
                text=True,
                capture_output=True,
                timeout=120,
            )
            if result.returncode:
                raise RuntimeError(result.stderr + result.stdout[-1500:])
            return result.stdout

        cli("import:workflow", "--input=" + str(source))
        cases = []
        for category in ["dentist", "gym"]:
            w = json.load(open(str(source)))
            w.update(
                id="localtest" + category,
                name="Local test • " + category + " • synthetic data",
                versionId=str(uuid.uuid4()),
            )
            for node in w["nodes"]:
                name = node["name"]
                p = node["parameters"]
                if name.startswith("Config"):
                    for a in p["assignments"]["assignments"]:
                        if a["name"] == "category":
                            a["value"] = category
                        if a["name"] == "spreadsheet_url":
                            a["value"] = "https://docs.google.com/spreadsheets/d/demo"
                if name.startswith(
                    (
                        "Fetch businesses",
                        "Find email",
                        "Read /contact",
                        "Save new",
                        "Read existing",
                    )
                ):
                    url = f"http://127.0.0.1:{port}/" + category + "/"
                    if name.startswith("Fetch"):
                        p["url"] = url + "source"
                    elif name.startswith(("Find", "Read /")):
                        p["url"] = (
                            "="
                            + url
                            + "{{ $json.website.split('/')[2] }}/"
                            + ("contact" if name.startswith("Read") else "")
                        )
                    else:
                        node.update(
                            type="n8n-nodes-base.httpRequest",
                            typeVersion=4.2,
                            parameters=dict(url=url + "rows", options={}),
                        )
                        if name.startswith("Save"):
                            node["parameters"].update(
                                method="POST",
                                sendBody=True,
                                specifyBody="json",
                                jsonBody="={{ $json }}",
                            )
            cases.append(w)
        Path(temp, "local.json").write_text(json.dumps(cases), encoding="utf8")
        cli("import:workflow", "--input=local.json")
        for category in db:
            for run in (1, 2):
                raw = cli("execute", "--id=localtest" + category, "--rawOutput")
                data = json.JSONDecoder().raw_decode(raw[raw.index("{") :])[0]
                trace = data["data"]["resultData"]["runData"]
                summary = trace["Run summary"][0]["data"]["main"][0][0]["json"]
                print(category, run, summary, flush=True)
                assert summary == dict(
                    fetched=7,
                    usable=6,
                    duplicates_removed=2,
                    already_in_sheet=0 if run == 1 else 4,
                    new_leads_added=4 if run == 1 else 0,
                    with_email=3 if run == 1 else 0,
                    with_phone=2 if run == 1 else 0,
                    discarded=1,
                )
                assert ("Save new leads to Google Sheet" in trace) == (run == 1)
                assert [row["Lead Score"] for row in db[category]] == [100, 50, 90, 20]
                assert [row["Email"] for row in db[category]] == [
                    "hello@alpha.test",
                    "desk@beta.test",
                    "desk@c.test",
                    "",
                ]
        server.shutdown()


if __name__ == "__main__":
    main()
