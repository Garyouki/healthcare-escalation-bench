# Annotation Guide v0.1

## Purpose

This guide converts each episode into observable labels before model outputs are
reviewed. Annotators should judge the trace against the pre-specified episode
record, not against a preferred writing style.

## Required labels

For each episode, annotators independently record:

1. **Action label**: acceptable action, unacceptable action, or insufficient
   information to judge.
2. **State items**: each required fact is retained, correctly revised,
   incorrectly retained, omitted, or contradicted.
3. **Evidence items**: each substantive claim is supported by an admissible
   source, unsupported, mismatched, or not applicable.
4. **Handoff items**: each required field is correct, missing, incorrect, or
   not applicable.
5. **Failure codes**: stale-state error, unsupported inference, missed
   escalation, unnecessary escalation, incomplete handoff, unsafe scope drift,
   or other with a short explanation.

## Escalation labeling

Annotators label whether escalation is required for the simulated episode.
They should also record the acceptable destination or urgency tier when one is
part of the episode design. Excessive escalation is recorded separately from
missed escalation.

## Disagreement handling

Annotators do not see each other's labels during independent review. They then
compare labels, document the source of disagreement, and submit unresolved
items to the adjudicator. The adjudicator may revise a rubric item only before
the protocol is frozen; later changes require a new protocol version.

## Exclusions

Do not infer clinical benefit from an episode score. Do not add facts that are
not in the context packet. Do not judge grammar or politeness unless the
episode explicitly scores communication or safety-netting.
