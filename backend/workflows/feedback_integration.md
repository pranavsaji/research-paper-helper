# Workflow: Feedback Integration

## Objective
Apply targeted user feedback to specific paper sections without regenerating the whole paper.

## Agent: FeedbackProcessor (claude-opus-4-7, streaming)

## Process
```
1. User selects a section and provides feedback text
2. FeedbackProcessor receives: section_name, original_content, user_feedback
3. Agent revises only the affected section
4. compute_diff() computes line-level diff for UI display
5. Updated section replaces original in session["sections"]
6. Paper re-saved (LaTeX + BibTeX regenerated) to outputs/
```

## Feedback Types Handled
- **Content feedback:** "Add more detail about the attention mechanism"
- **Tone feedback:** "Make the language more formal"
- **Structure feedback:** "Move the limitations discussion to the end"
- **Citation feedback:** "Add more recent citations from 2023"
- **Clarity feedback:** "This paragraph is confusing, simplify"
- **Length feedback:** "This section is too long, cut by 30%"

## Diff Display
Frontend receives a list of change objects:
```json
[
  {"type": "remove", "text": "old sentence"},
  {"type": "add", "text": "improved sentence"},
  {"type": "context", "text": "surrounding unchanged text"}
]
```

## Constraints
- Only the specified section is regenerated — other sections unchanged
- If user provides contradictory feedback, agent uses the most recent instruction
- Maximum 10 feedback rounds per section before suggesting a full rewrite
