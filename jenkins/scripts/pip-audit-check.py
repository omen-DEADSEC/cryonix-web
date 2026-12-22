"""Decide the pip-audit result from its JSON report (used by audit-dependencies.sh).

Fails only on vulnerabilities that have a fixed version to upgrade to. Vulnerabilities with no
fixed version yet are listed as warnings and do not fail the build: the same rule as Trivy's
--ignore-unfixed in scan-images.sh (decided by Abdullah, 23 Dec 2026). They stay visible in every
run, and they start failing it as soon as a fixed version is published.

Usage: python3 pip-audit-check.py <pip-audit JSON report>
"""

import json
import sys


def main(report_path):
    with open(report_path, encoding="utf-8") as report:
        report_data = json.load(report)

    fixable, unfixed = [], []
    for dependency in report_data.get("dependencies", []):
        for vulnerability in dependency.get("vulns", []):
            row = (dependency["name"], dependency.get("version", "?"), vulnerability["id"])
            fixes = vulnerability.get("fix_versions") or []
            if fixes:
                fixable.append((*row, ", ".join(fixes)))
            else:
                unfixed.append(row)

    for name, version, vuln_id in unfixed:
        print(f"WARNING (no fixed version yet, not failing): {name} {version} {vuln_id}")
    for name, version, vuln_id, fixes in fixable:
        print(f"VULNERABLE: {name} {version} {vuln_id} -> upgrade to {fixes}")

    if fixable:
        print(f"{len(fixable)} vulnerability(ies) with a fixed version: upgrade these packages.")
        return 1
    print("No vulnerabilities with a fixed version.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
