"""
State machine orchestrating all agents. Manages sessions and SSE streaming.

States:
  IDLE → TOPIC_ANALYSIS → PARALLEL_RESEARCH → SYNTHESIS
       → IDEA_GENERATION → AWAITING_USER_SELECTION
       → OUTLINING → WRITING → REVIEWING
       → AWAITING_FEEDBACK → FORMATTING → DONE
"""
import asyncio
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncGenerator

SESSIONS_DIR = Path("sessions")
SESSIONS_DIR.mkdir(exist_ok=True)

from agents.best_practices import get_best_practices
from agents.feedback_processor import apply_feedback as agent_apply_feedback, compute_diff
from agents.idea_generator import generate_ideas
from agents.literature_search import run_literature_search
from agents.outline import generate_outline
from agents.reviewer import review_section, revise_section_with_review
from agents.synthesis import synthesize_literature
from agents.topic_analyst import analyze_topic
from agents.venue_recommender import recommend_venues
from agents.writer import write_abstract, write_section
from agents.ai_detector import detect_ai_signals
from agents.quality_scorer import score_paper_quality
from agents.conference_finder import find_conferences
from agents.figure_generator import generate_figure_prompts
from tools.bibtex_builder import build_bibtex
from tools.generate_latex import generate_latex
from tools.generate_docx import generate_docx
from tools.compile_pdf import compile_pdf
from tools.parse_pdf import parse_pdf
from tools.save_output import save_output
from tools.vector_store import upsert_papers


class Orchestrator:
    def __init__(self):
        self._sessions: dict[str, dict[str, Any]] = {}
        self._load_sessions_from_disk()

    def _load_sessions_from_disk(self):
        for path in sorted(SESSIONS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                data = json.loads(path.read_text())
                sid = data.get("id")
                if sid:
                    data.setdefault("papers", [])
                    self._sessions[sid] = data
            except Exception:
                pass

    def _save_session(self, session_id: str):
        session = self._sessions[session_id]
        path = SESSIONS_DIR / f"{session_id}.json"
        saveable = {k: v for k, v in session.items() if k != "papers"}
        # Save citation-relevant fields only (not full abstracts) to keep file small
        saveable["papers_lite"] = [
            {k: p.get(k, "") for k in ("title", "authors", "year", "venue", "doi", "url", "source")}
            for p in session.get("papers", [])
        ]
        saveable["paper_count"] = len(session.get("papers", []))
        saveable["updated_at"] = datetime.now(timezone.utc).isoformat()
        # Persist new analysis fields
        saveable["ai_detection"] = session.get("ai_detection")
        saveable["quality_score"] = session.get("quality_score")
        saveable["conferences"] = session.get("conferences")
        saveable["figures"] = session.get("figures", [])
        path.write_text(json.dumps(saveable, default=str))

    def list_sessions(self) -> list[dict[str, Any]]:
        result = []
        for path in sorted(SESSIONS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                data = json.loads(path.read_text())
                qs = data.get("quality_score")
                result.append({
                    "id": data.get("id"),
                    "topic": data.get("topic"),
                    "state": data.get("state"),
                    "created_at": data.get("created_at"),
                    "updated_at": data.get("updated_at"),
                    "paper_title": data.get("outline", {}).get("paper_title"),
                    "paper_count": data.get("paper_count", 0),
                    "idea_count": len(data.get("ideas", [])),
                    "selected_idea_id": data.get("selected_idea", {}).get("id") if data.get("selected_idea") else None,
                    "output_dir": data.get("output_dir"),
                    "quality_overall_score": qs.get("overall_score") if isinstance(qs, dict) else None,
                })
            except Exception:
                pass
        return result

    def init_session(self, session_id: str, topic: str):
        self._sessions[session_id] = {
            "id": session_id,
            "topic": topic,
            "state": "IDLE",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "topic_config": {},
            "papers": [],
            "venues": {},
            "best_practices": {},
            "synthesis": {},
            "ideas": [],
            "selected_idea": None,
            "outline": {},
            "sections": {},
            "reviews": {},
            "output_dir": None,
            "ai_detection": None,
            "quality_score": None,
            "conferences": None,
            "figures": [],
        }

    def get_session(self, session_id: str) -> dict[str, Any]:
        if session_id not in self._sessions:
            path = SESSIONS_DIR / f"{session_id}.json"
            if path.exists():
                data = json.loads(path.read_text())
                # Restore papers from lite snapshot so BibTeX can be rebuilt
                data["papers"] = data.pop("papers_lite", [])
                self._sessions[session_id] = data
            else:
                raise ValueError(f"Session {session_id} not found")
        return self._sessions[session_id]

    def _event(self, event_type: str, data: Any) -> dict:
        return {"event": event_type, "data": json.dumps(data)}

    async def run_pipeline(self, session_id: str) -> AsyncGenerator[dict, None]:
        """Phase 1–5: topic → search → synthesis → ideas."""
        session = self.get_session(session_id)
        topic = session["topic"]

        # ── TOPIC ANALYSIS ──────────────────────────────────────────────────
        session["state"] = "TOPIC_ANALYSIS"
        yield self._event("agent_start", {"agent": "TopicAnalyst", "message": f"Analyzing topic: {topic}"})

        try:
            topic_config = await asyncio.to_thread(analyze_topic, topic)
            session["topic_config"] = topic_config
            yield self._event("agent_done", {
                "agent": "TopicAnalyst",
                "result": {
                    "domain": topic_config.get("domain"),
                    "format": topic_config.get("format"),
                    "keywords": topic_config.get("keywords", []),
                    "section_structure": topic_config.get("section_structure", []),
                }
            })
        except Exception as e:
            yield self._event("error", {"agent": "TopicAnalyst", "message": str(e)})
            return

        # ── PARALLEL RESEARCH ───────────────────────────────────────────────
        session["state"] = "PARALLEL_RESEARCH"
        yield self._event("agent_start", {"agent": "LiteratureSearch", "message": "Searching across arXiv, Semantic Scholar, CrossRef..."})
        yield self._event("agent_start", {"agent": "BestPractices", "message": "Researching field conventions..."})
        yield self._event("agent_start", {"agent": "VenueRecommender", "message": "Finding publication venues..."})
        yield self._event("agent_start", {"agent": "ConferenceFinder", "message": "Finding conferences worldwide..."})

        search_queries = topic_config.get("search_queries", [topic])
        domain = topic_config.get("domain", "")
        paper_type = topic_config.get("paper_type", "empirical")
        paper_format = topic_config.get("format", "ieee")

        papers_task = run_literature_search(session_id, search_queries, domain)
        best_practices_task = asyncio.to_thread(get_best_practices, topic, domain, paper_format)
        venues_task = asyncio.to_thread(recommend_venues, topic, domain, paper_type)
        conferences_task = asyncio.to_thread(find_conferences, topic, domain)

        try:
            papers, best_practices, venues, conferences = await asyncio.gather(
                papers_task, best_practices_task, venues_task, conferences_task
            )
        except Exception as e:
            yield self._event("error", {"agent": "ParallelResearch", "message": str(e)})
            return

        session["papers"] = papers
        session["best_practices"] = best_practices
        session["venues"] = venues
        session["conferences"] = conferences

        yield self._event("agent_done", {
            "agent": "LiteratureSearch",
            "result": {"paper_count": len(papers), "sources": list({p["source"] for p in papers})}
        })
        yield self._event("agent_done", {"agent": "BestPractices", "result": best_practices})
        yield self._event("agent_done", {"agent": "VenueRecommender", "result": venues})
        yield self._event("agent_done", {
            "agent": "ConferenceFinder",
            "result": {
                "us_count": len(conferences.get("us_conferences", [])),
                "intl_count": len(conferences.get("international_conferences", [])),
                "workshops_count": len(conferences.get("workshops", [])),
            }
        })

        # ── SYNTHESIS ────────────────────────────────────────────────────────
        session["state"] = "SYNTHESIS"
        yield self._event("agent_start", {"agent": "SynthesisAgent", "message": "Reading and synthesizing papers..."})

        try:
            synthesis = await asyncio.to_thread(synthesize_literature, session_id, topic, papers)
            session["synthesis"] = synthesis
            yield self._event("agent_done", {
                "agent": "SynthesisAgent",
                "result": {
                    "gaps_found": len(synthesis.get("research_gaps", [])),
                    "themes": [t["theme"] for t in synthesis.get("key_themes", [])],
                }
            })
        except Exception as e:
            yield self._event("error", {"agent": "SynthesisAgent", "message": str(e)})
            return

        # ── IDEA GENERATION ──────────────────────────────────────────────────
        session["state"] = "IDEA_GENERATION"
        yield self._event("agent_start", {"agent": "IdeaGenerator", "message": "Generating novel research ideas..."})

        try:
            ideas = await asyncio.to_thread(generate_ideas, topic, synthesis, best_practices, session_id)
            session["ideas"] = ideas
            yield self._event("agent_done", {"agent": "IdeaGenerator", "result": {"ideas": ideas}})
        except Exception as e:
            yield self._event("error", {"agent": "IdeaGenerator", "message": str(e)})
            return

        session["state"] = "AWAITING_USER_SELECTION"
        self._save_session(session_id)
        yield self._event("pipeline_complete", {
            "state": "AWAITING_USER_SELECTION",
            "message": "Research complete. Select an idea to begin writing.",
            "session_id": session_id,
        })

    async def ingest_pdf(self, session_id: str, file_path: str, filename: str) -> str:
        session = self.get_session(session_id)
        parsed = await asyncio.to_thread(parse_pdf, file_path)
        paper = {
            "id": f"user:{uuid.uuid4()}",
            "source": "user_upload",
            "title": parsed.get("title", filename),
            "abstract": parsed.get("abstract", ""),
            "authors": [],
            "year": "",
            "url": "",
            "full_text": parsed.get("full_text", ""),
        }
        session["papers"].append(paper)
        upsert_papers(session_id, [paper])
        return paper["id"]

    async def run_writing_pipeline(
        self,
        session_id: str,
        idea_id: int,
        user_notes: str,
    ) -> AsyncGenerator[dict, None]:
        """Phase 6–9: outline → write → review → format."""
        session = self.get_session(session_id)
        ideas = session["ideas"]

        matching = [i for i in ideas if i.get("id") == idea_id]
        if not matching:
            yield self._event("error", {"message": f"Idea {idea_id} not found"})
            return

        idea = matching[0]
        session["selected_idea"] = idea
        topic_config = session["topic_config"]
        best_practices = session["best_practices"]

        # ── OUTLINE ──────────────────────────────────────────────────────────
        session["state"] = "OUTLINING"
        yield self._event("agent_start", {"agent": "OutlineAgent", "message": f"Creating outline for: {idea['title']}"})

        try:
            outline = await asyncio.to_thread(generate_outline, idea, topic_config, best_practices, user_notes)
            session["outline"] = outline
            yield self._event("agent_done", {"agent": "OutlineAgent", "result": outline})
        except Exception as e:
            yield self._event("error", {"agent": "OutlineAgent", "message": str(e)})
            return

        # ── WRITE SECTIONS ───────────────────────────────────────────────────
        session["state"] = "WRITING"
        sections_data = outline.get("sections", [])
        # skip Abstract — write it last
        body_sections = [s for s in sections_data if s.get("name", "").lower() != "abstract"
                         and s.get("name", "").lower() != "references"]

        completed_sections: dict[str, str] = {}

        for section in body_sections:
            sname = section.get("name", "")
            yield self._event("agent_start", {"agent": "WritingAgent", "message": f"Writing section: {sname}"})

            section_text = ""
            try:
                gen = write_section(section, outline, topic_config, idea, session_id, session["papers"])
                for token in gen:
                    yield self._event("token", {"section": sname, "text": token})
                    section_text += token
            except Exception as e:
                yield self._event("error", {"agent": "WritingAgent", "section": sname, "message": str(e)})
                continue

            # ── REVIEW THIS SECTION ──────────────────────────────────────────
            session["state"] = "REVIEWING"
            yield self._event("agent_start", {"agent": "ReviewAgent", "message": f"Reviewing: {sname}"})

            try:
                review = await asyncio.to_thread(
                    review_section, sname, section_text, outline, topic_config
                )
                session["reviews"][sname] = review

                if review.get("needs_revision") and review.get("revision_priority") in ("critical", "important"):
                    yield self._event("agent_start", {"agent": "WritingAgent", "message": f"Revising {sname} based on review..."})
                    section_text = await asyncio.to_thread(
                        revise_section_with_review, section_text, review, sname, topic_config
                    )

                yield self._event("agent_done", {
                    "agent": "ReviewAgent",
                    "section": sname,
                    "result": {
                        "quality_score": review.get("quality_score"),
                        "issues": len(review.get("issues", [])),
                        "figure_suggestions": review.get("figure_table_suggestions", []),
                    }
                })
            except Exception as e:
                yield self._event("error", {"agent": "ReviewAgent", "section": sname, "message": str(e)})

            completed_sections[sname] = section_text
            yield self._event("section_complete", {"section": sname, "content": section_text})
            session["state"] = "WRITING"

        # ── WRITE ABSTRACT LAST ───────────────────────────────────────────────
        yield self._event("agent_start", {"agent": "WritingAgent", "message": "Writing abstract..."})
        abstract_text = ""
        try:
            gen = write_abstract(outline, completed_sections, topic_config, idea)
            for token in gen:
                yield self._event("token", {"section": "Abstract", "text": token})
                abstract_text += token
        except Exception as e:
            yield self._event("error", {"agent": "WritingAgent", "section": "Abstract", "message": str(e)})

        completed_sections["Abstract"] = abstract_text
        session["sections"] = completed_sections
        yield self._event("section_complete", {"section": "Abstract", "content": abstract_text})

        # ── FORMAT + SAVE ─────────────────────────────────────────────────────
        session["state"] = "FORMATTING"
        yield self._event("agent_start", {"agent": "Formatter", "message": "Generating LaTeX and saving..."})

        try:
            output_dir = await self._format_and_save(session)
            session["output_dir"] = output_dir
            yield self._event("agent_done", {"agent": "Formatter", "result": {"output_dir": output_dir}})
        except Exception as e:
            yield self._event("error", {"agent": "Formatter", "message": str(e)})

        # ── AI DETECTION + QUALITY SCORING + FIGURE GENERATION ──────────────
        session["state"] = "DONE"
        try:
            combined_text = "\n\n".join(v for v in session["sections"].values() if v)
            if combined_text.strip():
                ai_detection, quality_score, figures = await asyncio.gather(
                    asyncio.to_thread(detect_ai_signals, combined_text),
                    asyncio.to_thread(
                        score_paper_quality,
                        session["sections"],
                        session["outline"],
                        session["topic_config"],
                    ),
                    asyncio.to_thread(
                        generate_figure_prompts,
                        session["sections"],
                        session["outline"],
                        session["topic_config"],
                        session.get("selected_idea", {}),
                    ),
                )
                session["ai_detection"] = ai_detection
                session["quality_score"] = quality_score
                session["figures"] = figures
        except Exception as analysis_err:
            import logging
            logging.getLogger(__name__).warning(f"Post-writing analysis failed: {analysis_err}")

        self._save_session(session_id)
        yield self._event("pipeline_complete", {
            "state": "DONE",
            "message": "Paper complete! Download your LaTeX, PDF, and BibTeX files.",
            "session_id": session_id,
            "output_dir": session.get("output_dir"),
        })

    async def _format_and_save(self, session: dict[str, Any]) -> str:
        outline = session["outline"]
        sections = session["sections"]
        papers = session["papers"]
        topic_config = session["topic_config"]
        topic = session["topic"]
        paper_format = topic_config.get("format", "ieee")

        # Build paper dict for LaTeX template
        section_list = []
        for s in outline.get("sections", []):
            sname = s.get("name", "")
            if sname in sections:
                section_list.append({"name": sname, "content": sections[sname]})

        paper_dict = {
            "title": outline.get("paper_title", topic),
            "authors": ["Author Name"],  # placeholder for user to fill
            "abstract": sections.get("Abstract", ""),
            "keywords": outline.get("abstract_keywords", []),
            "sections": section_list,
            "contributions": outline.get("contributions_list", []),
        }

        latex = generate_latex(paper_dict, paper_format)
        bibtex = build_bibtex(papers[:30])

        metadata = {
            "topic": topic,
            "idea": session.get("selected_idea", {}),
            "format": paper_format,
            "citation_style": topic_config.get("citation_style", ""),
            "paper_count": len(papers),
            "outline": outline,
        }

        tmp_tex = Path(".tmp") / f"{session['id']}.tex"
        tmp_tex.parent.mkdir(exist_ok=True)
        tmp_tex.write_text(latex)

        pdf_path = await compile_pdf(str(tmp_tex))
        output_dir = save_output(topic, latex, bibtex, metadata, pdf_path)

        # Also save .docx alongside the LaTeX output
        try:
            docx_bytes = generate_docx(paper_dict, paper_format)
            docx_path = Path(output_dir) / "paper.docx"
            docx_path.write_bytes(docx_bytes)
        except Exception as docx_err:
            # Non-fatal — log but don't abort
            import logging
            logging.getLogger(__name__).warning(f"DOCX generation failed: {docx_err}")

        return output_dir

    async def apply_feedback(
        self,
        session_id: str,
        section_name: str,
        user_feedback: str,
    ) -> AsyncGenerator[dict, None]:
        session = self.get_session(session_id)
        original = session["sections"].get(section_name, "")

        if not original:
            yield self._event("error", {"message": f"Section '{section_name}' not found"})
            return

        session["state"] = "AWAITING_FEEDBACK"
        yield self._event("agent_start", {"agent": "FeedbackProcessor", "message": f"Revising {section_name}..."})

        revised_text = ""
        try:
            gen = agent_apply_feedback(
                section_name, original, user_feedback,
                session["outline"], session["topic_config"], session["selected_idea"] or {}
            )
            for token in gen:
                yield self._event("token", {"section": section_name, "text": token})
                revised_text += token
        except Exception as e:
            yield self._event("error", {"agent": "FeedbackProcessor", "message": str(e)})
            return

        # Compute diff for UI
        diff = compute_diff(original, revised_text)
        session["sections"][section_name] = revised_text

        # Re-save output with updated section
        try:
            output_dir = await self._format_and_save(session)
            session["output_dir"] = output_dir
        except Exception:
            pass

        yield self._event("section_complete", {
            "section": section_name,
            "content": revised_text,
            "diff": diff,
        })
        yield self._event("agent_done", {"agent": "FeedbackProcessor", "result": {"section": section_name}})
