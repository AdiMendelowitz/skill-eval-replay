# Reading rule for the blind check of hidden scoring rules

Written 29 December 2026 before any reader started. The rule and the analysis below don't change afterwards.

## What a reader gets

One folder per task, in random order with a neutral number: `prompt.md` (the task text), `environment/` (the files the agent is given), `grader/` (the tests that decide pass or fail) and `skills/`. Reference solutions, difficulty labels and results are left out.

## Three questions for each task

Judge from the viewpoint of a competent expert who has the prompt and the files in `environment/`, but not the skills or the grader.

- **hidden**: does the grader require a specific value, threshold, rule, convention, method, name or format that the prompt and the input files don't state, that a competent expert could reasonably choose differently and so fail, AND that the skills supply? `yes`, `no` or `unclear`.
- **solution**: do the skills contain code or an answer that does most of this particular task, so that running or lightly adapting it would pass? General library or tool instructions don't count. `yes`, `no` or `unclear`.
- **unfair**: does the grader require something specific that is stated in neither the prompt, the input files nor the skills? `yes`, `no` or `unclear`.

A standard default that nearly every expert would use counts as stated. If the grader's tolerance accepts the reasonable alternatives, the answer is `no`. Every `yes` needs the file and line in the grader and, for the first two, in the skills.

## Analysis, fixed in advance

1. Agreement between the two readers on `hidden`: share of equal answers and Cohen's kappa, with `unclear` counted as `no`.
2. Main split: `hidden` = both readers say yes. Side check: at least one reader says yes.
3. Average gain and number of tasks in each group, with a 95% interval from resampling tasks, over the tasks that have public files.
4. Among tasks passed under 10% of the time without skills: how many reach 50% with skills, in each group.
5. The earlier single reading of the 18 tasks with the biggest gains is compared with the blind readers but doesn't overrule them.

## Known limits

Both readers are Claude models, so they can share blind spots. They read the public task files of 9 December 2026, which may differ from the versions used in the runs. Two of the 89 tasks have no public files. The task names inside some files could be recognised.
