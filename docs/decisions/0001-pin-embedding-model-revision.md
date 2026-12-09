# Decision 0001: Pin the default embedding model revision

## Context

Embedding IDs and stored vectors previously used a model name without an immutable Hugging Face revision. The same name can resolve to changed model files later, which risks mixing vectors from incompatible model snapshots.

## Decision

Pin the default `sentence-transformers/all-MiniLM-L6-v2` to commit `5641a7880f40ebf4035d05e60c5f9b7a9c272c84`. Keep the model name and revision configurable, but require the revision override to be a 40-character commit SHA. Persist the revision and installed Sentence Transformers / Transformers versions, and include them in the deterministic embedding ID.

## Alternatives considered

- Keep `main` as a moving reference: simpler updates, but weak reproducibility.
- Pin only a model name: does not identify an immutable model snapshot.
- Vendor model files: reproducible offline, but adds large binary assets and complicates updates.

## Consequences

Model updates become explicit configuration changes and produce distinct embedding IDs. The model remains downloaded into the normal Hugging Face cache. Existing Phase 04 artifacts are readable as legacy data with unknown model revision/version; regenerate them before vector indexing. Runtime verification is still required on a machine with the ML dependencies and model access.
