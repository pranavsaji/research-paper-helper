# Workflow: Best Practices Research

## Objective
Determine field-specific writing conventions to guide WritingAgent.

## Agent: BestPractices (claude-sonnet-4-6)

## Format Detection Rules
| Domain Signal | Format Assigned |
|--------------|----------------|
| "machine learning", "deep learning", "NLP", "CV" | neurips |
| "computer science", "software", "systems", "robotics" | ieee |
| "medicine", "clinical", "patient", "disease", "trial" | imrad |
| "biology", "genetics", "molecular", "cell" | imrad |
| "psychology", "behavior", "cognitive", "social" | apa |
| "physics", "chemistry", "materials", "quantum" | aps |
| "engineering" (non-CS) | ieee |
| default | ieee |

## Key Outputs
- **abstract_guidelines:** word count range, required components
- **citation_density:** citations per page (CS: 10-15/page, medicine: 20-30/page)
- **section_word_counts:** target word counts per section
- **tone:** formal/semi-formal, active/passive voice norms
- **reproducibility_standards:** code release expectations (ML), data sharing (medicine)

## Field-Specific Notes
- **ML/AI:** GitHub repo link expected, ablation studies required
- **Medicine:** CONSORT/PRISMA checklists if applicable, ethics board approval
- **Psychology:** power analysis, effect sizes, pre-registration
- **Physics:** error bars on all measurements, statistical significance
