"""Check the call-site decisions made by each inlining policy."""
from pathlib import Path
import re
import subprocess
import sys

opt, plugin, policy = sys.argv[1:]
fixture = Path(__file__).with_name("ir") / "parser-inline.ll"
ir = subprocess.check_output([opt, "-load-pass-plugin", plugin, f"-passes={policy},verify",
                              "-S", fixture, "-o", "-"], text=True)
groups = dict(re.findall(r"^attributes #(\d+) = \{ ([^}]*) \}", ir, re.M))
expected = {
    "inline-v1": {"h": "alwaysinline", "s": "", "b": "noinline", "field": ""},
    "inline-v2": {"h": "", "s": "", "b": "", "field": "alwaysinline"},
}
for result, attr in expected[policy].items():
    call = next(line for line in ir.splitlines() if f"%{result} = call" in line)
    group = re.search(r"#(\d+)", call)
    actual = groups[group[1]] if group else ""
    assert actual == attr, (policy, call, actual, attr)
