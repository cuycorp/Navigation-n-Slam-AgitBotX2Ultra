---
paths:
  - "docs/report/**"
---

# Writing in the report

## Top-down structure, for every question

1. **Direct answer first.** One to three sentences that answer the question on their own.
2. **Then the details.** Expand into the subtopics the answer depends on, in order of importance.
3. **Examples only where needed.** Add the minimum examples that make a point concrete (a number, a frame name, a command). No decorative examples.
4. **Finish with the complete answer.** A short closing paragraph that restates the answer with the details now in place.

Keep it tight: the exported report must stay within 2–3 pages, as the brief requires.

## Resources at the end of every question

- End each Part 1 and Part 2 question with a **Resources** list.
- List **every** source that contributed something that isn't the author's own reasoning:
  - documentation pages (with the SDK or doc version);
  - URDF or repository files;
  - papers, videos and forum posts;
  - **AI assistance (Claude)** when it produced content or explanations used in the answer.
- Give a link and a short label for each. Don't list sources that weren't actually used.
- Also add each new source to `docs/assignment/resources.md`.

## Don't

- Don't invent measurements or results. Leave a clear `TODO` until the data exists.
- Don't rewrite the author's own notes beyond what was asked.
