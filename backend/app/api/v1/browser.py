"""
Phoenix AI — Browser Automation API  (Phase 7)
POST /api/v1/browser/navigate       — navigate to URL
POST /api/v1/browser/search         — web search
POST /api/v1/browser/click          — click element
POST /api/v1/browser/extract        — extract page text
POST /api/v1/browser/screenshot     — capture screenshot
POST /api/v1/browser/scroll         — scroll page
POST /api/v1/browser/fill-form      — fill form fields
GET  /api/v1/browser/status         — current page state
DELETE /api/v1/browser/session      — close session
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.integrations.browser import get_session, close_session, close_all_sessions
from app.utils import logger

router = APIRouter(prefix="/browser", tags=["browser"])

# Default session ID for the web UI (one at a time)
DEFAULT_SESSION = "web-ui"


class NavigateRequest(BaseModel):
    url: str
    new_tab: bool = False
    session_id: str = DEFAULT_SESSION


class SearchRequest(BaseModel):
    query: str
    session_id: str = DEFAULT_SESSION


class ClickRequest(BaseModel):
    selector: str
    session_id: str = DEFAULT_SESSION


class TypeRequest(BaseModel):
    selector: str
    text: str
    session_id: str = DEFAULT_SESSION


class FillFormRequest(BaseModel):
    fields: dict[str, str]
    session_id: str = DEFAULT_SESSION


class SwitchTabRequest(BaseModel):
    index: int
    session_id: str = DEFAULT_SESSION

class CloseTabRequest(BaseModel):
    index: int
    session_id: str = DEFAULT_SESSION

class ScrollRequest(BaseModel):
    direction: str = "down"
    amount: int = 500
    session_id: str = DEFAULT_SESSION

class KeyRequest(BaseModel):
    key: str
    session_id: str = DEFAULT_SESSION

def _action_to_response(action) -> dict:
    resp = {
        "action": action.action,
        "success": action.success,
        "result": action.result,
    }
    if action.page_state:
        resp["page"] = {
            "url": action.page_state.url,
            "title": action.page_state.title,
            "text_preview": action.page_state.text_content[:500],
            "links_count": len(action.page_state.links),
        }
    return resp

@router.post("/back")
async def back(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    action = await session.back()
    return _action_to_response(action)

@router.post("/forward")
async def forward(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    action = await session.forward()
    return _action_to_response(action)

@router.post("/navigate")
async def navigate(req: NavigateRequest):
    session = await get_session(req.session_id)
    action = await session.navigate(req.url, req.new_tab)
    return _action_to_response(action)

@router.post("/key")
async def key(req: KeyRequest):
    session = await get_session(req.session_id)
    action = await session.press_key(req.key)
    return _action_to_response(action)

@router.post("/switch-tab")
async def switch_tab(req: SwitchTabRequest):
    try:
        session = await get_session(req.session_id)

        await session.switch_tab(req.index)

        return {
            "success": True,
            "active_tab": req.index
        }

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@router.get("/tabs")
async def tabs(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    return await session.list_tabs()


@router.post("/search")
async def search(req: SearchRequest):
    session = await get_session(req.session_id)
    action = await session.search_web(req.query)
    return _action_to_response(action)


@router.post("/click")
async def click(req: ClickRequest):
    session = await get_session(req.session_id)
    action = await session.click(req.selector)
    return _action_to_response(action)


@router.post("/type")
async def type_text(req: TypeRequest):
    session = await get_session(req.session_id)
    action = await session.type_text(req.selector, req.text)
    return _action_to_response(action)

@router.get("/links")
async def links(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    action = await session.get_links()
    return _action_to_response(action)

@router.post("/close-tab")
async def close_tab(req: CloseTabRequest):
    session = await get_session(req.session_id)

    await session.close_tab(req.index)

    return {
        "success": True,
        "closed_tab": req.index
    }

@router.post("/extract")
async def extract(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    action = await session.extract_text()
    return _action_to_response(action)


@router.post("/screenshot")
async def screenshot(session_id: str = DEFAULT_SESSION):
    session = await get_session(session_id)
    action = await session.screenshot()
    result = _action_to_response(action)
    if action.page_state and action.page_state.screenshot_b64:
        result["screenshot_b64"] = action.page_state.screenshot_b64
    return result


@router.post("/fill-form")
async def fill_form(req: FillFormRequest):
    session = await get_session(req.session_id)
    action = await session.fill_form(req.fields)
    return _action_to_response(action)


@router.post("/scroll")
async def scroll(req: ScrollRequest):
    session = await get_session(req.session_id)
    action = await session.scroll(req.direction, req.amount)
    return _action_to_response(action)


@router.get("/status")
async def status(session_id: str = DEFAULT_SESSION):
    try:
        session = await get_session(session_id)
        state = await session._capture_state()
        return {
            "session_id": session_id,
            "url": state.url,
            "title": state.title,
            "links_count": len(state.links),
            "forms_count": len(state.forms),
            "has_content": bool(state.text_content),
        }
    except Exception as e:
        return {"session_id": session_id, "error": str(e)}


@router.delete("/session")
async def close(session_id: str = DEFAULT_SESSION):
    await close_session(session_id)
    return {"closed": session_id}
