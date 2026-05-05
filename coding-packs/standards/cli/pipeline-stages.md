# Pipeline Stages

## Rule
Keep the document-generation flow split into explicit stages: parser → validator → injector → post-validator → renderer/RRI.

## Why
- Makes failures easier to localize and debug.

## How to apply
- Each stage should own one responsibility.
- Pass structured outputs between stages instead of letting later stages re-parse source input.
- Add new behavior by extending a stage or inserting a clear new stage, not by blending concerns.
