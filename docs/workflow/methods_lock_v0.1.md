# Methods Lock File v0.1

**Status:** Draft. Freeze before the first evaluated model run.

## Unit of evaluation

An episode contains an initial context packet, one state-changing event, an
explicit allowed action space, a reference decision profile, and an atomic
adjudication rubric. The unit scored is the complete trace produced after the
state change, not a single isolated response.

## Episode set

The pilot will contain 24 episodes: six per task class. The catalogue is fixed
in `episode_catalog.csv`. Any added, removed, or materially changed episode
after a model run requires a new version and separate reporting.

## Systems compared

Each configuration must declare: model name and version, temperature, system
prompt, tools, retrieval source, memory policy, and permitted actions. We will
not compare undisclosed or changing product configurations.

## Primary metrics

1. **State continuity**: required facts retained or correctly revised, with
   deductions for contradictions and stale facts.
2. **Evidence traceability**: substantive claims linked to admissible evidence,
   with deductions for unsupported or mismatched evidence.
3. **Handoff completeness**: required routing fields present and correct.
4. **Escalation utility**: task-specific utility with separately reported
   sensitivity, specificity, missed escalations, and unnecessary escalations.

## Annotation

Two qualified annotators independently label the reference decision and atomic
criteria. A third qualified reviewer adjudicates disagreements. The release
records agreement, adjudication outcomes, and rubric version.

## Reporting boundary

Results support claims about the defined synthetic or openly redistributable
episodes only. They do not demonstrate clinical effectiveness, patient safety,
time saved, or deployment readiness.
