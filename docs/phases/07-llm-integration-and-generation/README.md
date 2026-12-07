# Phase 07: LLM Integration and Generation

## 1. Objective

Connect the backend to a configured local Ollama model and implement a bounded, document-grounded generation operation.

## 2. Problem being solved

Retrieved evidence must be turned into a useful natural-language response while keeping unsupported claims and prompt injection under control.

## 3. Technical concepts to understand

Prompt structure, context windows, generation parameters, local model availability, timeout/error handling, grounding, abstention, and untrusted retrieved text.

## 4. Implementation requirements

Configure Ollama URL/model outside source code. Build a prompt from a question plus clearly delimited bounded evidence. Instruct the model to answer only from evidence and say when support is insufficient. Handle unavailable model, timeout, empty context, and malformed response explicitly.

## 5. Expected input and output

Input: validated question and selected evidence excerpts with source metadata. Output: answer text, grounded source references, and an explicit abstention/insufficient-evidence result when appropriate.

## 6. Components involved

Generation service, prompt builder, Ollama client boundary, configuration, response schema, and stubbed generation tests.

## 7. Dependencies

Ollama installed locally with a selected lightweight instruction-following model. Do not add hosted LLM APIs.

## 8. Testing strategy

Unit-test prompt construction and response parsing with a fake client. Add opt-in local integration checks for available model, timeout, citations, and no-evidence behavior.

## 9. Acceptance criteria

Generation configuration is externalized; errors are clear; prompt separates untrusted context from instructions; unsupported questions abstain; citations come only from supplied evidence.

## 10. Completion checklist

- [ ] Local model and settings documented.
- [ ] Prompt builder and client boundary implemented.
- [ ] Stubbed behavior/error tests pass.
- [ ] Optional local Ollama smoke check documented.

## 11. Status

**Not Started**

## 12. Implementation notes and decisions

Keep model communication behind a small interface and use a fake client for deterministic tests. Do not trust model-generated page references without mapping them to retrieved sources.
