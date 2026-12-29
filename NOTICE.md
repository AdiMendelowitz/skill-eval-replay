# Notice

The code of this repository is under the MIT licence in `LICENSE`. What follows came from others.

## Data

`data/s2-rows-primary.jsonl.gz` and `data/s2-rows-pooled.jsonl.gz` come from the SkillsBench trial results (`benchflow/skillsbench-leaderboard` on Hugging Face, revision f104580363a9642563593c475620196ecd36687d), under the Apache License 2.0 (`LICENSES/Apache-2.0.txt`). The rows were reduced to the fields the analysis reads and filtered to the trials with and without skills.

`data/second-dataset.json.gz` holds pass, fail and error marks taken from the evaluation reports in `ASSERT-KTH/agentic-evals-artifacts` on Hugging Face, revision 5db0c4b69382d160a313d7ceaded915398c63e13, by Bjarni Haukur Bjarnason, André Silva and Martin Monperrus (arXiv 2602.07150), under the Creative Commons Attribution 4.0 licence (https://creativecommons.org/licenses/by/4.0/). The reports were reduced to one mark for each task and run. The authors did not review or endorse this analysis.

`map/vals-costs.json` and `map/vals-breakdown.json` come from https://www.vals.ai/benchmarks/skillsbench by Vals AI, under the Creative Commons Attribution 4.0 licence (https://creativecommons.org/licenses/by/4.0/). The first was reduced to the cost and pass rate of each setup, the second to its pass rate, cost, time, steps and token counts.

`map/task-domains.json` holds SkillsBench's own domain and difficulty labels for its tasks, read from https://www.skillsbench.ai/tasks on 2026-12-29.

`map/hidden-rules.json` holds the answers of two Claude readers about SkillsBench's public task files (https://github.com/benchflow-ai/skillsbench, Apache License 2.0, commit c4fd665). The SkillsBench authors did not review or endorse them. `map/skill-sizes.json` holds the size in bytes of the skill files of the same tasks, from the same commit.

## NVIDIA SkillEvaluator, commit 54511aa

Two threshold values are used in `replay/rules.py`. Apache License 2.0 (`LICENSES/Apache-2.0.txt`).

    Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.

## Lettering of the figures

`scripts/figure_glyphs.json` holds the outlines, widths and kerning of the printable ASCII characters of the font Josefin Sans at weights 300 and 400 (`ofl/josefinsans` in github.com/google/fonts, commit 0fd277cf519ed2c02e63e4e19220f4cf6103df51). The figures in `docs/img/` are drawn with them. `figure_glyphs.json` is under the SIL Open Font License 1.1 (`LICENSES/OFL-1.1.txt`).

    Copyright 2010 The Josefin Sans Project Authors (https://github.com/ThomasJockin/JosefinSansFont-master), with Reserved Font Name "Josefin Sans".

## MIT licensed projects

- SkillCheck, commit d237183d: its verdict rule, ported in replay/rules.py. Copyright (c) 2026 Saim Shafique
- dotnet/skills, commit 33c0c744: its sign test, ported in replay/rules.py. Copyright (c) .NET Foundation and Contributors
- agent-skill-eval, commit c64a3842: its interval rule, ported in replay/rules.py. Copyright (c) 2026 skill-eval contributors
- skill-eval-harness, commit 64bc5b2: its sign-flip test, ported in replay/rules.py. Copyright (c) 2026 Adewale
- @microsoft/vally-cli 0.23.0: its McNemar rule, ported in replay/rules.py. Copyright (c) Microsoft Corporation.
- evalstats, commit bf7beee (Python package): output of its code, stored in tools/fixtures/replay/evalstats.json. Copyright (c) 2026 Ian Arawjo
- skill-placebo, commit caeb74c: published figures repeated in expected/replay-I.json. Copyright (c) 2026 Simon Sudarushkin

Cited, with no code or rows copied:

- July replay study, commit 1117405c. Copyright (c) 2026 William Huang
- SWE-Skills-Bench, commit 4d3450d. Copyright (c) 2026 Yi Zhang

## Test fixtures in tools/fixtures/replay

- `issue952.json`: verdict table transcribed from dotnet/skills issue 952.
- `golden.json`: made-up pass or fail records, and what the pinned SkillCheck, dotnet/skills, vally-cli, agent-skill-eval and skill-eval-harness code returned for them. The NVIDIA results apply its two thresholds, and the paired t results come from this repository. No source code of those projects is in it.
- `evalstats.json`: some of those records, every single-run result table of 20 tasks, and the intervals or errors that the pinned evalstats package returned for them.

The MIT licence of the projects above:

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
    rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
    persons to whom the Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
    Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
    WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
    COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
    OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
