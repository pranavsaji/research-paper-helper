# Workflow: Venue Recommendation

## Objective
Recommend 5 journals and 5 conferences best suited for the research topic.

## Agent: VenueRecommender

## Scoring Criteria (per venue)
1. **Scope Match** (high/medium/low) — does the venue regularly publish on this topic?
2. **Prestige/Tier** — impact factor for journals, CORE ranking (A*/A/B) for conferences
3. **Acceptance Rate** — lower is more selective; match to paper's expected contribution size
4. **Turnaround Time** — relevant if user has a deadline
5. **Open Access** — flag OA venues for maximum visibility

## Decision Guide for Users
| Goal | Recommended Venue Type |
|------|----------------------|
| Maximum impact + visibility | High-IF journal |
| Fast dissemination | arXiv preprint + workshop |
| Career milestone | Top-tier conference (A*) |
| Broad audience | Survey journal |
| Interdisciplinary work | Interdisciplinary journal |

## Predatory Venue Detection
- Flag any venue not indexed by SCOPUS, Web of Science, or DBLP
- Warn user about venues with: no peer review, excessive fees, implausible review times (<2 weeks)

## Output Format
```json
{
  "journals": [...5 journals with IF, acceptance rate, scope_match, open_access],
  "conferences": [...5 conferences with tier, acceptance_rate, typical_deadline],
  "recommendation_rationale": "...",
  "predatory_warning": "..."
}
```
