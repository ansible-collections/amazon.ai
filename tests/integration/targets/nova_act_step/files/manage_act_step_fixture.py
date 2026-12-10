#!/usr/bin/env python
# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Create a Nova Act act and the call results for its first step.

The observation is captured with headless Playwright from a local page and serialized the way the
AWS Nova Act SDK does it (commit 37907cec, ``BurstBackend.step`` and ``CallResult.from_sdk_call_result``):
an ``initiateAct`` result of ``{}`` followed by a ``takeObservation`` result holding the JSON observation.
Calls returned by the model are never executed.

Prints ``{"act_id": ..., "call_results": [...]}`` as JSON on stdout.
"""

import argparse
import base64
import http.server
import json
import threading
import time

import boto3
from playwright.sync_api import sync_playwright

PAGE = b"""<!DOCTYPE html>
<html>
  <head><title>Ansible Nova Act step test</title></head>
  <body>
    <h1>Ansible Nova Act step test</h1>
    <button id="ansible-test-button" type="button">Ansible test</button>
  </body>
</html>
"""

# Copied from the SDK's nova_act.util.common_js_expressions.Expressions.
GET_VIEWPORT_SIZE = """() => {
    return {
        scrollHeight: document.body.scrollHeight,
        scrollLeft: window.scrollX,
        scrollTop: window.scrollY,
        scrollWidth: document.body.scrollWidth,
        width: window.innerWidth,
        height: window.innerHeight,
    }
}"""
GET_USER_AGENT = "() => navigator.userAgent"


class _PageHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # pylint: disable=invalid-name
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, format, *args):  # pylint: disable=redefined-builtin
        pass


def take_observation() -> dict:
    server = http.server.HTTPServer(("127.0.0.1", 0), _PageHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="load")
                root = page.locator(":root")
                dimensions = root.evaluate(GET_VIEWPORT_SIZE)
                user_agent = root.evaluate(GET_USER_AGENT)
                screenshot = page.screenshot(type="jpeg", quality=100)
                active_url = page.url
            finally:
                browser.close()
    finally:
        server.shutdown()

    # The SDK's default actuator does not save the DOM, so idToBboxMap and simplifiedDOM are empty.
    return {
        "activeURL": active_url,
        "browserDimensions": {
            "scrollHeight": dimensions["scrollHeight"],
            "scrollLeft": dimensions["scrollLeft"],
            "scrollTop": dimensions["scrollTop"],
            "scrollWidth": dimensions["scrollWidth"],
            "windowHeight": dimensions["height"],
            "windowWidth": dimensions["width"],
        },
        "idToBboxMap": {},
        "screenshotBase64": "data:image/jpeg;base64," + base64.b64encode(screenshot).decode("ascii"),
        "simplifiedDOM": "",
        "timestamp_ms": int(time.time() * 1000),
        "userAgent": user_agent,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", required=True)
    parser.add_argument("--workflow-definition-name", required=True)
    parser.add_argument("--workflow-run-id", required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--task", required=True)
    args = parser.parse_args()

    observation = take_observation()

    client = boto3.client("nova-act", region_name=args.region)
    act = client.create_act(
        workflowDefinitionName=args.workflow_definition_name,
        workflowRunId=args.workflow_run_id,
        sessionId=args.session_id,
        task=args.task,
    )

    call_results = [
        {"call_id": "initiateAct", "content": [{"text": json.dumps({})}]},
        {"call_id": "takeObservation", "content": [{"text": json.dumps(observation)}]},
    ]
    print(json.dumps({"act_id": act["actId"], "call_results": call_results}))


if __name__ == "__main__":
    main()
