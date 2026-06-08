"""FastAPI web server for the TWAK-AGENT dashboard."""

import json
import time
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape
import uvicorn

from config import Config
from agent.core import TwakAgent
from agent.strategies import list_strategies, get_strategy

app = FastAPI(title="TWAK-AGENT Dashboard")

# Global state
agent: Optional[TwakAgent] = None
agent_thread: Optional[threading.Thread] = None
config: Optional[Config] = None
cycle_running = False
last_decision = None

# Templates
templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"
_jinja_env = Environment(
    loader=FileSystemLoader(str(templates_dir)),
    autoescape=select_autoescape(["html", "xml"]),
    auto_reload=False,
)

def _render(name: str, ctx: dict) -> str:
    tmpl = _jinja_env.get_template(name)
    return tmpl.render(ctx)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


def get_app():
    return app


def start_agent_loop(interval_min: int = 30):
    """Run the agent decision loop in a background thread."""
    global agent, cycle_running, last_decision
    cycle_running = True
    while cycle_running:
        try:
            decision = agent.run_cycle()
            last_decision = decision.to_dict()
            print(f"[TWAK] Cycle {decision.cycle_id}: {decision.decision} (conf={decision.confidence})")
        except Exception as e:
            print(f"[TWAK] Cycle error: {e}")
        time.sleep(interval_min * 60)


@app.on_event("startup")
async def startup():
    global agent, config
    config = Config.load()
    agent = TwakAgent(
        config=config.__dict__,
        strategy_id="dca_sentiment",
    )
    print(f"TWAK-AGENT started with strategy: {agent.strategy['name']}")


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    global last_decision, agent
    decisions = []
    if agent:
        log_file = Path("logs") / f"decisions_{datetime.now().strftime('%Y%m%d')}.jsonl"
        if log_file.exists():
            with open(log_file) as f:
                for line in f.readlines()[-20:]:
                    try:
                        decisions.append(json.loads(line.strip()))
                    except:
                        pass

    html = _render("index.html", {
        "request": request,
        "last_decision": last_decision,
        "decisions": decisions,
        "strategy": agent.strategy if agent else {},
        "app_config": config.to_dict() if config else {},
        "portfolio": agent.portfolio if agent else None,
    })
    return HTMLResponse(html)


@app.get("/api/status")
async def api_status():
    global last_decision, agent, cycle_running
    return {
        "running": cycle_running,
        "strategy": agent.strategy["name"] if agent else "N/A",
        "last_decision": last_decision,
        "portfolio": {
            "total_usd": agent.portfolio.total_usd if agent else 0,
            "usdt_balance": agent.portfolio.usdt_balance if agent else 0,
            "invested_pct": agent.portfolio.invested_pct if agent else 0,
            "positions": len(agent.portfolio.positions) if agent else 0,
        } if agent else {},
    }


@app.get("/api/decisions")
async def api_decisions():
    global agent
    decisions = []
    if agent:
        log_file = Path("logs") / f"decisions_{datetime.now().strftime('%Y%m%d')}.jsonl"
        if log_file.exists():
            with open(log_file) as f:
                for line in f.readlines()[-50:]:
                    try:
                        decisions.append(json.loads(line.strip()))
                    except:
                        pass
    return {"decisions": decisions}


@app.get("/api/strategies")
async def api_strategies():
    return {"strategies": list_strategies()}


@app.post("/api/cycle")
async def api_run_cycle():
    global agent, last_decision
    if agent:
        decision = agent.run_cycle()
        last_decision = decision.to_dict()
        return last_decision
    return {"error": "Agent not initialized"}


@app.post("/api/strategy/switch")
async def api_switch_strategy(strategy_id: str = Form(...)):
    global agent
    if agent and agent.switch_strategy(strategy_id):
        return {"status": "ok", "strategy": agent.strategy["name"]}
    return {"status": "error", "message": "Strategy not found or agent not initialized"}


@app.post("/api/cycle/toggle")
async def api_toggle_cycle():
    global agent, cycle_running, agent_thread
    if cycle_running:
        cycle_running = False
        return {"running": False}
    else:
        agent_thread = threading.Thread(
            target=start_agent_loop,
            args=(config.interval_min if config else 30,),
            daemon=True,
        )
        agent_thread.start()
        return {"running": True}


def run_server(host: str = "0.0.0.0", port: int = 8080):
    """Start the web server."""
    print(f"TWAK-AGENT Dashboard: http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
