import asyncio
import json
import uuid
from pathlib import Path
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

load_dotenv()

from orchestrator import Orchestrator

app = FastAPI(title="Research Paper Helper", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = Orchestrator()


class StartRequest(BaseModel):
    topic: str


class SelectIdeaRequest(BaseModel):
    idea_id: int
    notes: str = ""


class FeedbackRequest(BaseModel):
    section: str
    feedback: str


@app.post("/api/research/start")
async def start_research(body: StartRequest):
    session_id = str(uuid.uuid4())
    orchestrator.init_session(session_id, body.topic)

    async def stream():
        async for event in orchestrator.run_pipeline(session_id):
            yield event

    return EventSourceResponse(stream())


@app.get("/api/research/{session_id}/papers")
async def get_papers(session_id: str):
    session = orchestrator.get_session(session_id)
    return {"papers": session.get("papers", [])}


@app.post("/api/research/{session_id}/upload")
async def upload_paper(session_id: str, file: UploadFile = File(...)):
    orchestrator.get_session(session_id)  # validates session exists
    content = await file.read()
    tmp_path = Path(".tmp") / f"{uuid.uuid4()}.pdf"
    tmp_path.parent.mkdir(exist_ok=True)
    tmp_path.write_bytes(content)

    paper_id = await orchestrator.ingest_pdf(session_id, str(tmp_path), file.filename or "uploaded.pdf")
    return {"paper_id": paper_id, "filename": file.filename}


@app.get("/api/research/{session_id}/ideas")
async def get_ideas(session_id: str):
    session = orchestrator.get_session(session_id)
    return {"ideas": session.get("ideas", [])}


@app.post("/api/research/{session_id}/select")
async def select_idea(session_id: str, body: SelectIdeaRequest):
    async def stream():
        async for event in orchestrator.run_writing_pipeline(session_id, body.idea_id, body.notes):
            yield event

    return EventSourceResponse(stream())


@app.post("/api/research/{session_id}/feedback")
async def give_feedback(session_id: str, body: FeedbackRequest):
    async def stream():
        async for event in orchestrator.apply_feedback(session_id, body.section, body.feedback):
            yield event

    return EventSourceResponse(stream())


@app.get("/api/research/{session_id}/venues")
async def get_venues(session_id: str):
    session = orchestrator.get_session(session_id)
    return {"venues": session.get("venues", [])}


@app.get("/api/research/{session_id}/export")
async def export_paper(session_id: str):
    session = orchestrator.get_session(session_id)
    output_dir = session.get("output_dir")
    if not output_dir:
        raise HTTPException(status_code=404, detail="Paper not yet generated")
    return {
        "latex_path": f"{output_dir}/paper.tex",
        "pdf_path": f"{output_dir}/paper.pdf",
        "bibtex_path": f"{output_dir}/references.bib",
    }


@app.get("/api/research/{session_id}/download/{file_type}")
async def download_file(session_id: str, file_type: str):
    session = orchestrator.get_session(session_id)
    output_dir = session.get("output_dir")
    if not output_dir:
        raise HTTPException(status_code=404, detail="Paper not yet generated")

    ext_map = {"latex": "paper.tex", "pdf": "paper.pdf", "bibtex": "references.bib", "docx": "paper.docx"}
    filename = ext_map.get(file_type)
    if not filename:
        raise HTTPException(status_code=400, detail="Invalid file type")

    path = Path(output_dir) / filename
    if not path.exists():
        # BibTeX may be empty/missing — regenerate on the fly
        if file_type == "bibtex":
            from tools.bibtex_builder import build_bibtex
            bib = build_bibtex(session.get("papers", []))
            path.write_text(bib, encoding="utf-8")
        else:
            raise HTTPException(status_code=404, detail="File not found")

    media_map = {
        "latex": "application/x-tex",
        "pdf": "application/pdf",
        "bibtex": "text/plain",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    return FileResponse(
        str(path),
        filename=filename,
        media_type=media_map.get(file_type, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/research/{session_id}/references")
async def get_references(session_id: str):
    """Return BibTeX content as plain text for the paper view page."""
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")
    output_dir = session.get("output_dir")
    if output_dir:
        bib_path = Path(output_dir) / "references.bib"
        if bib_path.exists() and bib_path.stat().st_size > 0:
            return {"bibtex": bib_path.read_text(encoding="utf-8")}
    # Regenerate from papers_lite
    from tools.bibtex_builder import build_bibtex
    bib = build_bibtex(session.get("papers", []))
    return {"bibtex": bib}


@app.get("/api/research/{session_id}/analysis")
async def get_analysis(session_id: str):
    """Return AI detection, quality score, and conference recommendations.
    Runs analysis on-demand if not already stored (handles old sessions)."""
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")

    from agents.ai_detector import detect_ai_signals
    from agents.quality_scorer import score_paper_quality
    from agents.conference_finder import find_conferences

    needs_save = False
    sections = session.get("sections", {})
    combined_text = "\n\n".join(v for v in sections.values() if v)

    if not session.get("ai_detection") and combined_text.strip():
        try:
            session["ai_detection"] = await asyncio.to_thread(detect_ai_signals, combined_text)
            needs_save = True
        except Exception:
            pass

    if not session.get("quality_score") and sections:
        try:
            session["quality_score"] = await asyncio.to_thread(
                score_paper_quality,
                sections,
                session.get("outline", {}),
                session.get("topic_config", {}),
            )
            needs_save = True
        except Exception:
            pass

    if not session.get("conferences"):
        try:
            topic = session.get("topic", "")
            domain = session.get("topic_config", {}).get("domain", "")
            session["conferences"] = await asyncio.to_thread(find_conferences, topic, domain)
            needs_save = True
        except Exception:
            pass

    if not session.get("figures"):
        try:
            from agents.figure_generator import generate_figure_prompts
            sections = session.get("sections", {})
            if sections:
                session["figures"] = await asyncio.to_thread(
                    generate_figure_prompts,
                    sections,
                    session.get("outline", {}),
                    session.get("topic_config", {}),
                    session.get("selected_idea", {}),
                )
                needs_save = True
        except Exception:
            pass

    if needs_save:
        orchestrator._save_session(session_id)

    return {
        "ai_detection": session.get("ai_detection"),
        "quality_score": session.get("quality_score"),
        "conferences": session.get("conferences"),
        "figures": session.get("figures", []),
    }


@app.get("/api/research/{session_id}/figures")
async def get_figures(session_id: str):
    """Return AI-generated image prompts for the paper's figures."""
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")
    figures = session.get("figures", [])
    if not figures and session.get("sections"):
        from agents.figure_generator import generate_figure_prompts
        try:
            figures = await asyncio.to_thread(
                generate_figure_prompts,
                session["sections"],
                session.get("outline", {}),
                session.get("topic_config", {}),
                session.get("selected_idea", {}),
            )
            session["figures"] = figures
            orchestrator._save_session(session_id)
        except Exception:
            pass
    return {"figures": figures}


@app.post("/api/research/{session_id}/enhance")
async def enhance_paper(session_id: str):
    """Re-write every section using AI-detection + quality-score findings. SSE stream."""
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")

    from agents.enhancer import enhance_section

    ai_signals = (session.get("ai_detection") or {}).get("signals", [])
    qs = session.get("quality_score") or {}
    quality_issues = qs.get("improvement_suggestions", [])
    dimensions = qs.get("dimensions", [])
    sections = session.get("sections", {})
    outline = session.get("outline", {})
    topic_config = session.get("topic_config", {})

    if not sections:
        raise HTTPException(status_code=400, detail="No sections found — paper not yet written")

    async def stream():
        enhanced: dict[str, str] = {}
        for name, original in sections.items():
            if not original.strip():
                continue
            yield {"event": "agent_start", "data": json.dumps({"agent": "Enhancer", "message": f"Enhancing: {name}"})}
            section_text = ""
            try:
                gen = enhance_section(name, original, ai_signals, quality_issues, dimensions, topic_config, outline)
                for token in gen:
                    yield {"event": "token", "data": json.dumps({"section": name, "text": token})}
                    section_text += token
            except Exception as e:
                yield {"event": "error", "data": json.dumps({"section": name, "message": str(e)})}
                section_text = original
            enhanced[name] = section_text
            yield {"event": "section_complete", "data": json.dumps({"section": name, "content": section_text})}
            yield {"event": "agent_done", "data": json.dumps({"agent": "Enhancer", "section": name})}

        # Save enhanced sections and rebuild outputs
        session["sections"] = enhanced
        try:
            from tools.generate_latex import generate_latex
            from tools.bibtex_builder import build_bibtex
            from tools.compile_pdf import compile_pdf
            from tools.save_output import save_output
            from tools.generate_docx import generate_docx
            from pathlib import Path

            section_list = []
            for s in outline.get("sections", []):
                sname = s.get("name", "")
                if sname in enhanced:
                    section_list.append({"name": sname, "content": enhanced[sname]})
            paper_dict = {
                "title": outline.get("paper_title", session.get("topic", "")),
                "authors": ["Author Name"],
                "abstract": enhanced.get("Abstract", ""),
                "keywords": outline.get("abstract_keywords", []),
                "sections": section_list,
                "contributions": outline.get("contributions_list", []),
            }
            latex = generate_latex(paper_dict, topic_config.get("format", "ieee"))
            bibtex = build_bibtex(session.get("papers", [])[:30])
            metadata = {"topic": session.get("topic"), "enhanced": True, "format": topic_config.get("format", "ieee")}
            tmp_tex = Path(".tmp") / f"{session_id}_enhanced.tex"
            tmp_tex.parent.mkdir(exist_ok=True)
            tmp_tex.write_text(latex)
            pdf_path = await compile_pdf(str(tmp_tex))
            output_dir = save_output(session.get("topic", "enhanced"), latex, bibtex, metadata, pdf_path)
            session["output_dir"] = output_dir
            # Regenerate docx
            try:
                docx_path = Path(output_dir) / "paper.docx"
                generate_docx(paper_dict, topic_config.get("format", "ieee"), str(docx_path))
            except Exception:
                pass
        except Exception as fmt_err:
            yield {"event": "error", "data": json.dumps({"message": f"Format error: {fmt_err}"})}

        # Clear old analysis so rescore runs fresh on enhanced text
        session["ai_detection"] = None
        session["quality_score"] = None
        session["figures"] = []
        orchestrator._save_session(session_id)

        yield {"event": "pipeline_complete", "data": json.dumps({
            "state": "DONE",
            "message": "Enhancement complete.",
            "session_id": session_id,
        })}

    return EventSourceResponse(stream())


@app.post("/api/research/{session_id}/rescore")
async def rescore(session_id: str):
    """Clear cached analysis and re-run all scorers fresh."""
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")

    # Clear all cached analysis so get_analysis re-runs everything
    session["ai_detection"] = None
    session["quality_score"] = None
    session["conferences"] = None
    session["figures"] = []
    orchestrator._save_session(session_id)
    return {"status": "cleared"}


@app.get("/api/sessions")
async def list_sessions():
    return {"sessions": orchestrator.list_sessions()}


@app.get("/api/research/{session_id}")
async def get_session(session_id: str):
    try:
        session = orchestrator.get_session(session_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "id": session.get("id"),
        "topic": session.get("topic"),
        "state": session.get("state"),
        "created_at": session.get("created_at"),
        "ideas": session.get("ideas", []),
        "outline": session.get("outline", {}),
        "sections": session.get("sections", {}),
        "venues": session.get("venues", {}),
        "selected_idea": session.get("selected_idea"),
        "output_dir": session.get("output_dir"),
        "topic_config": session.get("topic_config", {}),
    }


@app.get("/api/health")
async def health():
    return {"status": "ok"}
