#!/usr/bin/env python3

import argparse
import os
import re
import sys
import urllib.request
import json
from typing import Any

def process_http_exception(
    e: urllib.error.HTTPError,
    headers: dict[str,str],
    payload: str,
) -> None:
    print('** Error **')
    print(f"Headers: {headers}")
    print(f"Payload: {payload}")
    print(f"URL: {e.url}")
    print(f"Reason: {e.reason}")
    print(f"HTTP Code: {e.code}")
    if e.fp is not None:
        print(f"Body: " + e.fp.read().decode('UTF-8'))
    exit(1)

def convert_annotations(
    input_file: str,
    prepend_path: str
) -> dict[str,Any]:
    ansible_lint_output = input_file.read().split("\n")

    annotations = []

    if len(ansible_lint_output) == 0:
        print("No lines to process")
        exit(0)

    line_regex = re.compile('^(.*?):(\\d+?):\\s(.*)$')
    parsed_lines = []
    for line in ansible_lint_output:
        if len(line) == 0:
            continue

        line_match = line_regex.match(line)

        if not line_match:
            continue

        # path must be relative
        prepend_path = prepend_path.strip('/')
        if prepend_path != '':
            prepend_path += '/'
        path = prepend_path + line_match.group(1).lstrip('/')
        line = int(line_match.group(2))
        message = line_match.group(3)

        # max message limit is 450, make it clear when we truncate them
        if len(message) > 450:
            message = message[:447] + "..."

        annotations.append({
            "external_id": "ansible-lint-annotation%d" % (len(annotations)+1,),
            "title": "linting report",
            "annotation_type": "CODE_SMELL",
            "summary": message,
            "severity": "MEDIUM",
            "path": path,
            "line": line
        })

    return annotations

def submit_report(annotations: dict[str,Any]):
    repo_owner = os.environ["BITBUCKET_REPO_OWNER"]
    repo_slug = os.environ["BITBUCKET_REPO_SLUG"]
    commit = os.environ["BITBUCKET_COMMIT"]

    proxy_config = {'http' : 'http://localhost:29418'}
    proxy_support = urllib.request.ProxyHandler(proxy_config)
    opener = urllib.request.build_opener(proxy_support)
    urllib.request.install_opener(opener)

    headers = {
      "Accept": "application/json",
      "Content-Type": "application/json"
    }

    report = {
        "title": "linting report",
        "details": "This reports includes %d issues." % len(annotations),
        "report_type": "TEST",
    }

    # submit report
    jsondata = json.dumps(report).encode('UTF-8')
    url = f"http://api.bitbucket.org/2.0/repositories/{repo_owner}/{repo_slug}/commit/{commit}/reports/ansible-lint-001"
    req = urllib.request.Request(url, method="PUT",
                           data=jsondata, headers=headers)
    try:
        response = urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        process_http_exception(e, headers, jsondata)

    print(response.read().decode('UTF-8'))

    while len(annotations) > 1:
        # submit annotations in blocks of 100
        jsondata = json.dumps(annotations[:100]).encode('UTF-8')
        url = f"http://api.bitbucket.org/2.0/repositories/{repo_owner}/{repo_slug}/commit/{commit}/reports/ansible-lint-001/annotations"
        req = urllib.request.Request(url, method="POST",
                               data=jsondata, headers=headers)

        try:
            response = urllib.request.urlopen(req)
        except urllib.error.HTTPError as e:
            process_http_exception(e, headers, jsondata)

        print(response.read().decode('UTF-8'))

        annotations = annotations[100:]

def main() -> (str,str):
    parser = argparse.ArgumentParser(description='Process some integers.')
    parser.add_argument(
            dest="input_file",
            action="store",
            help="output from 'ansible-lint -p' command.",
            type=argparse.FileType('r'),
            default=sys.stdin
        )
    parser.add_argument(
            "--path-prepend",
            dest="prepend_path",
            default="",
            action="store",
            help="Path to prepend files"
        )

    arguments = parser.parse_args()
    prepend_path = arguments.prepend_path

    return arguments.input_file, prepend_path

if __name__ == "__main__":
    input_file, prepend_path = main()
    annotations = convert_annotations(input_file, prepend_path)
    submit_report(annotations)
