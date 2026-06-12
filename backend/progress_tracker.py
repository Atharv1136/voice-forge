# progress_tracker.py
# Manages real-time SSE progress state per upload/generation session.

import asyncio
import json
from typing import Dict, List
from dataclasses import dataclass, field


@dataclass
class Step:
    id:     str
    label:  str
    status: str = "pending"   # pending | active | done | error
    detail: str = ""


@dataclass
class Session:
    session_id:  str
    steps:       List[Step] = field(default_factory=list)
    result:      dict       = field(default_factory=dict)
    finished:    bool       = False
    error:       str        = ""
    subscribers: List[asyncio.Queue] = field(default_factory=list)


_sessions: Dict[str, Session] = {}


def create_session(session_id: str, step_defs: List[tuple]) -> Session:
    steps = [Step(id=s, label=l) for s, l in step_defs]
    s = Session(session_id=session_id, steps=steps)
    _sessions[session_id] = s
    return s


def get_session(session_id: str):
    return _sessions.get(session_id)


async def update_step(session_id: str, step_id: str, status: str, detail: str = ""):
    s = _sessions.get(session_id)
    if not s:
        return
    for step in s.steps:
        if step.id == step_id:
            step.status = status
            step.detail = detail
            break
    await _broadcast(s)


async def finish_session(session_id: str, result: dict):
    s = _sessions.get(session_id)
    if not s:
        return
    s.result   = result
    s.finished = True
    await _broadcast(s)


async def fail_session(session_id: str, error: str):
    s = _sessions.get(session_id)
    if not s:
        return
    s.error    = error
    s.finished = True
    await _broadcast(s)


async def _broadcast(s: Session):
    payload = json.dumps({
        "steps":    [{"id": x.id, "label": x.label, "status": x.status, "detail": x.detail} for x in s.steps],
        "finished": s.finished,
        "result":   s.result,
        "error":    s.error
    })
    for q in s.subscribers:
        await q.put(payload)


def subscribe(session_id: str) -> asyncio.Queue:
    s = _sessions.get(session_id)
    if not s:
        return None
    q = asyncio.Queue()
    s.subscribers.append(q)
    return q


def cleanup_session(session_id: str):
    _sessions.pop(session_id, None)
