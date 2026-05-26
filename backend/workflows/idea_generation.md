# Workflow: Idea Generation

## Objective
Generate 5 novel, feasible, and publishable research ideas from synthesized literature.

## Agent: IdeaGenerator (claude-opus-4-7)

## Novelty Scoring Rubric (0.0–1.0)
| Score | Meaning |
|-------|---------|
| 0.9–1.0 | Highly novel — no directly related work found |
| 0.7–0.8 | Novel angle — some related work exists |
| 0.5–0.6 | Incremental — builds on existing work with clear gap |
| <0.5 | Too similar — reconsider or reframe |

## Idea Portfolio Balance
Each generation should include:
- 1 highly novel / high-risk idea
- 2 solid incremental contributions (publishable in 6-12 months)
- 1 survey/review paper idea (if field is mature)
- 1 interdisciplinary idea (combining this domain with another)

## Quality Criteria
Each idea must have:
- Specific, testable research question
- Concrete methodology sketch (not vague)
- Named target venue type
- Realistic feasibility assessment
- At least 2 identified risks

## Regeneration Trigger
If average novelty_score across 5 ideas < 0.5:
- Expand gap analysis
- Prompt agent to consider cross-domain approaches
- Regenerate once
