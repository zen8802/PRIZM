"""
PRIZM — Multi-Agent Data Science & Business Intelligence Engine
"Feed it data. Watch AI scientists argue about what it means."

FastAPI backend with WebSocket support for live agent streaming.
"""

import asyncio
import json
import os
import uuid
import tempfile
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load .env from project root (one level up from backend/)
load_dotenv(Path(__file__).parent.parent / ".env")

import pandas as pd
from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from profiler.data_profiler import DataProfiler
from profiler.advanced_stats import AdvancedStatistics
from agents.orchestrator import Orchestrator
from visualization.engine import VisualizationEngine
from db.models import init_db, SessionStore

# Initialize
app = FastAPI(
    title="PRIZM",
    description="Multi-Agent Data Science & Business Intelligence Engine",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)

    def disconnect(self, websocket: WebSocket, session_id: str):
        if session_id in self.active_connections:
            self.active_connections[session_id] = [
                ws for ws in self.active_connections[session_id] if ws != websocket
            ]

    async def broadcast(self, session_id: str, message: dict):
        if session_id in self.active_connections:
            dead = []
            for ws in self.active_connections[session_id]:
                try:
                    await ws.send_json(message)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self.active_connections[session_id].remove(ws)


manager = ConnectionManager()
profiler = DataProfiler()
viz_engine = VisualizationEngine()
advanced_stats = AdvancedStatistics()

# Demo data directory
DEMO_DIR = Path(__file__).parent / "demo"
UPLOAD_DIR = Path(tempfile.gettempdir()) / "prizm_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@app.on_event("startup")
async def startup():
    init_db()


# --- File Upload & Profiling ---

def read_file(file_path: str, filename: str) -> pd.DataFrame:
    """Read uploaded file into DataFrame."""
    ext = Path(filename).suffix.lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    elif ext == ".json":
        return pd.read_json(file_path)
    elif ext in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    elif ext == ".parquet":
        return pd.read_parquet(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a data file and get a session ID."""
    session_id = str(uuid.uuid4())[:8]

    # Save file
    file_path = UPLOAD_DIR / f"{session_id}_{file.filename}"
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    try:
        df = read_file(str(file_path), file.filename)
    except Exception as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to read file: {e}")

    SessionStore.create(session_id, file.filename, len(df), len(df.columns))

    # Return preview
    preview = df.head(10).to_dict(orient="records")
    columns = [{"name": col, "dtype": str(df[col].dtype)} for col in df.columns]

    return {
        "session_id": session_id,
        "filename": file.filename,
        "shape": list(df.shape),
        "columns": columns,
        "preview": preview,
    }


@app.post("/api/analyze/{session_id}")
async def start_analysis(session_id: str):
    """Start the full PRIZM analysis pipeline."""
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Find the data file — check uploads first, then demo datasets
    df = None
    files = list(UPLOAD_DIR.glob(f"{session_id}_*"))
    if files:
        df = read_file(str(files[0]), session["filename"])
    else:
        # Check demo datasets
        demo_path = DEMO_DIR / "datasets" / session["filename"]
        if demo_path.exists():
            df = read_file(str(demo_path), session["filename"])

    if df is None:
        raise HTTPException(status_code=404, detail="Data file not found")

    # Run in background
    asyncio.create_task(_run_pipeline(session_id, df))

    return {"status": "started", "session_id": session_id}


async def _run_pipeline(session_id: str, df: pd.DataFrame):
    """Run the complete analysis pipeline."""
    try:
        # Step 1: Profile
        SessionStore.update_status(session_id, "profiling")
        await manager.broadcast(session_id, {"stage": "profiling", "message": "Running statistical profiling..."})

        profile = profiler.profile(df)
        profile_dict = profile.to_dict()
        SessionStore.save_profile(session_id, json.dumps(profile_dict, default=str))

        await manager.broadcast(session_id, {
            "stage": "profiled",
            "profile": profile_dict,
        })

        # Step 2: Check if API key is available for agents
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            await manager.broadcast(session_id, {
                "stage": "no_api_key",
                "message": "No ANTHROPIC_API_KEY set. Profiling complete but agent analysis requires an API key.",
                "profile": profile_dict,
            })
            SessionStore.update_status(session_id, "profiled_only")
            return

        # Step 3: Run agent pipeline
        SessionStore.update_status(session_id, "analyzing")

        async def broadcast_fn(sid, msg):
            await manager.broadcast(sid, msg)
            # Save agent outputs
            if "output" in msg and isinstance(msg["output"], dict):
                stage = msg.get("stage", "")
                agent_name = stage.replace("_done", "").replace("_running", "")
                if agent_name:
                    SessionStore.save_agent_output(sid, agent_name, msg["output"])

        orchestrator = Orchestrator(broadcast_fn=broadcast_fn)
        result = await orchestrator.run(profile_dict, session_id)

        # Step 4: Generate visualizations BEFORE sending complete
        await manager.broadcast(session_id, {
            "stage": "generating_charts",
            "message": "Generating visualizations...",
        })

        try:
            if result.architect and "error" not in result.architect:
                viz_specs = viz_engine.render(df, result.architect, profile_dict)
                print(f"[PRIZM] Architect produced {len(result.architect.get('visualizations', []))} chart specs")
                print(f"[PRIZM] Engine rendered {len(viz_specs)} charts, {sum(1 for s in viz_specs if 'error' in s)} errors")
            else:
                print(f"[PRIZM] Architect failed or missing, falling back to auto-generate")
                viz_specs = viz_engine.render_auto(df, profile_dict)

            # If architect charts are all errors, fall back to auto
            if viz_specs and all("error" in s for s in viz_specs):
                print(f"[PRIZM] All architect charts errored, falling back to auto-generate")
                viz_specs = viz_engine.render_auto(df, profile_dict)

            # If no charts at all, always auto-generate
            if not viz_specs:
                print(f"[PRIZM] No charts produced, falling back to auto-generate")
                viz_specs = viz_engine.render_auto(df, profile_dict)

            print(f"[PRIZM] Final: sending {len(viz_specs)} charts to frontend")
        except Exception as viz_err:
            print(f"[PRIZM] Viz generation error: {viz_err}")
            import traceback
            traceback.print_exc()
            viz_specs = viz_engine.render_auto(df, profile_dict)

        result.visualizations = viz_specs
        # Serialize through JSON to sanitize numpy types before WebSocket send
        try:
            viz_json = json.loads(json.dumps(viz_specs, default=str))
        except Exception as json_err:
            print(f"[PRIZM] JSON serialization error: {json_err}")
            viz_json = viz_specs
        await manager.broadcast(session_id, {
            "stage": "visualizations_ready",
            "specs": viz_json,
        })

        # NOW send the final complete signal
        await manager.broadcast(session_id, {
            "stage": "complete",
            "report": result.storyteller,
            "total_cost": result.total_cost,
            "total_time": result.total_time,
        })

        # Save final result
        SessionStore.save_pipeline_result(
            session_id,
            json.dumps(result.to_dict(), default=str),
            result.total_cost,
            result.total_time,
        )

    except Exception as e:
        await manager.broadcast(session_id, {
            "stage": "error",
            "message": str(e),
        })
        SessionStore.update_status(session_id, "error")


# --- Demo Datasets ---

@app.get("/api/demos")
async def list_demos():
    """List available demo datasets."""
    demos = []
    datasets_dir = DEMO_DIR / "datasets"
    if datasets_dir.exists():
        for f in datasets_dir.iterdir():
            if f.suffix in (".csv", ".json"):
                demos.append({
                    "name": f.stem.replace("_", " ").title(),
                    "filename": f.name,
                    "size_kb": round(f.stat().st_size / 1024, 1),
                })
    return {"demos": demos}


@app.post("/api/demo/{dataset_name}")
async def load_demo(dataset_name: str):
    """Load a demo dataset. Returns precomputed results if available."""
    dataset_path = DEMO_DIR / "datasets" / dataset_name
    if not dataset_path.exists():
        # Try with csv extension
        dataset_path = DEMO_DIR / "datasets" / f"{dataset_name}.csv"
    if not dataset_path.exists():
        raise HTTPException(status_code=404, detail="Demo dataset not found")

    session_id = f"demo_{dataset_name.split('.')[0]}_{str(uuid.uuid4())[:4]}"
    df = read_file(str(dataset_path), dataset_path.name)

    SessionStore.create(session_id, dataset_path.name, len(df), len(df.columns))

    # Check for precomputed results
    precomputed_path = DEMO_DIR / "precomputed" / f"{dataset_path.stem}.json"
    precomputed = None
    if precomputed_path.exists():
        with open(precomputed_path) as f:
            precomputed = json.load(f)

    preview = df.head(10).to_dict(orient="records")
    columns = [{"name": col, "dtype": str(df[col].dtype)} for col in df.columns]

    return {
        "session_id": session_id,
        "filename": dataset_path.name,
        "shape": list(df.shape),
        "columns": columns,
        "preview": preview,
        "precomputed": precomputed,
    }


# --- Session Management ---

@app.get("/api/sessions")
async def list_sessions(limit: int = Query(default=20, le=100)):
    return {"sessions": SessionStore.list_sessions(limit)}


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Parse stored JSON
    result = dict(session)
    if result.get("profile_json"):
        result["profile"] = json.loads(result["profile_json"])
        del result["profile_json"]
    if result.get("pipeline_result_json"):
        result["pipeline_result"] = json.loads(result["pipeline_result_json"])
        del result["pipeline_result_json"]

    return result


@app.get("/api/session/{session_id}/profile")
async def get_profile(session_id: str):
    """Get just the statistical profile for a session."""
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.get("profile_json"):
        raise HTTPException(status_code=404, detail="Profile not yet computed")
    return json.loads(session["profile_json"])


@app.get("/api/session/{session_id}/variables")
async def get_variables(session_id: str):
    """Get semantic variable classification for a session."""
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Find data file
    df = None
    files = list(UPLOAD_DIR.glob(f"{session_id}_*"))
    if files:
        df = read_file(str(files[0]), session["filename"])
    else:
        demo_path = DEMO_DIR / "datasets" / session["filename"]
        if demo_path.exists():
            df = read_file(str(demo_path), session["filename"])

    if df is None:
        raise HTTPException(status_code=404, detail="Data file not found")

    from visualization.engine import VisualizationEngine
    sem = VisualizationEngine.classify_columns(df)

    variables = []
    for col in df.columns:
        series = df[col]
        sem_type = sem.get(col, "unknown")
        n_missing = int(series.isna().sum())
        missing_pct = round(n_missing / len(df) * 100, 1) if len(df) > 0 else 0

        # Key stat based on semantic type
        if sem_type == "binary":
            if pd.api.types.is_numeric_dtype(series):
                rate = series.mean() * 100
                key_stat = f"{rate:.1f}% positive"
            else:
                vc = series.value_counts()
                top = vc.index[0]
                key_stat = f"{top}: {vc.iloc[0]/len(df)*100:.1f}%"
        elif sem_type in ("categorical_nominal", "categorical_ordinal"):
            vc = series.value_counts()
            top = vc.index[0]
            key_stat = f"{top}: {vc.iloc[0]/len(df)*100:.0f}% (of {series.nunique()} values)"
        elif sem_type == "percentage":
            mean = series.mean()
            if series.max() <= 1.0:
                key_stat = f"Avg {mean*100:.1f}%"
            else:
                key_stat = f"Avg {mean:.1f}%"
        elif sem_type == "continuous" or sem_type == "count":
            mean = series.mean()
            median = series.median()
            key_stat = f"Mean {mean:.1f}, Median {median:.1f}"
        elif sem_type == "identifier":
            key_stat = f"{series.nunique():,} unique"
        elif sem_type == "temporal":
            key_stat = f"{series.nunique()} dates"
        else:
            key_stat = f"{series.nunique()} unique"

        # Sample values
        samples = series.dropna().head(3).tolist()
        sample_str = ", ".join(str(s)[:30] for s in samples)

        # Notes
        notes = []
        if sem_type == "identifier":
            notes.append("Excluded from analysis")
        if missing_pct > 40:
            notes.append("Too sparse to analyze reliably")
        elif missing_pct > 5:
            notes.append(f"{missing_pct}% missing values")

        variables.append({
            "name": col,
            "semantic_type": sem_type,
            "pandas_dtype": str(series.dtype),
            "sample_values": sample_str,
            "key_stat": key_stat,
            "notes": "; ".join(notes) if notes else "",
            "n_unique": int(series.nunique()),
            "n_missing": n_missing,
            "missing_pct": missing_pct,
        })

    preview = df.head(5).to_dict(orient="records")
    # Sanitize preview values
    import numpy as np
    clean_preview = []
    for row in preview:
        clean_row = {}
        for k, v in row.items():
            if pd.isna(v):
                clean_row[k] = None
            elif isinstance(v, (np.integer,)):
                clean_row[k] = int(v)
            elif isinstance(v, (np.floating,)):
                clean_row[k] = round(float(v), 4)
            else:
                clean_row[k] = str(v) if not isinstance(v, (int, float, str, bool)) else v
        clean_preview.append(clean_row)

    return {
        "columns": df.columns.tolist(),
        "variables": variables,
        "preview": clean_preview,
        "n_rows": len(df),
        "n_cols": len(df.columns),
    }


# --- WebSocket ---

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(websocket, session_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Client can send commands (future: re-run, filter, etc.)
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket, session_id)


# --- Health ---

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "version": "0.1.0",
        "has_api_key": bool(os.environ.get("ANTHROPIC_API_KEY")),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
