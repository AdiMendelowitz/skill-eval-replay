"""Header, output and environment helpers of the parts F to I."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import numpy as np
import scipy

from scripts import replay_run

ROOT = replay_run.ROOT
THIRD = ROOT/"out"/"third_party"


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def env_python(name):
    return str(ROOT/"out"/"envs"/name/"Scripts"/"python.exe")


def clean_environment():
    """The environment for a process that runs someone else's code, without the GitHub, Anthropic and Hugging Face
    tokens named here. Any other key stays."""
    return {k: v for k, v in os.environ.items()
            if k not in ("GH_TOKEN", "GITHUB_TOKEN", "ANTHROPIC_API_KEY", "HF_TOKEN")}


def write(name, result, body, inputs):
    """expected/replay-<name>.json with the header, a match or mismatch line and the body."""
    head = dict(prereg_md5=md5(ROOT/"docs"/"PREREG.md"), numpy=np.__version__, scipy=scipy.__version__,
                commit=replay_run.git("log", "-1", "--format=%H"), inputs=inputs)
    document = dict(header=head, result=result, **replay_run.fixed(body))
    path = ROOT/"expected"/f"replay-{name}.json"
    path.write_text(json.dumps(document, sort_keys=True, indent=1)+"\n", encoding="utf-8", newline="\n")
    print(name, result)
    return path
