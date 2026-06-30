from __future__ import annotations

from aiohttp import web

from server import PromptServer

from .client import RemoteVideoAPIError, test_connection
from .config_store import ConfigError, RemoteVideoConfig, delete_config, load_configs, upsert_config
from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS


WEB_DIRECTORY = "./web"


def _json_error(status: int, code: str, message: str):
    return web.json_response({"error": {"code": code, "message": message}}, status=status)


@PromptServer.instance.routes.get("/your_remote_video/configs")
async def list_remote_video_configs(request):
    return web.json_response({"configs": load_configs(include_secret=False)})


@PromptServer.instance.routes.post("/your_remote_video/configs")
async def create_remote_video_config(request):
    try:
        body = await request.json()
        return web.json_response({"config": upsert_config(body)}, status=201)
    except ConfigError as exc:
        return _json_error(400, "INVALID_CONFIG", str(exc))


@PromptServer.instance.routes.put("/your_remote_video/configs/{name}")
async def update_remote_video_config(request):
    try:
        body = await request.json()
        name = request.match_info["name"]
        return web.json_response({"config": upsert_config(body, original_name=name)})
    except ConfigError as exc:
        return _json_error(400, "INVALID_CONFIG", str(exc))


@PromptServer.instance.routes.delete("/your_remote_video/configs/{name}")
async def delete_remote_video_config(request):
    try:
        delete_config(request.match_info["name"])
        return web.json_response({"ok": True})
    except ConfigError as exc:
        return _json_error(400, "INVALID_CONFIG", str(exc))


@PromptServer.instance.routes.post("/your_remote_video/test")
async def test_remote_video_config(request):
    try:
        body = await request.json()
        config = RemoteVideoConfig.from_dict(body)
        return web.json_response(test_connection(config))
    except ConfigError as exc:
        return _json_error(400, "INVALID_CONFIG", str(exc))
    except RemoteVideoAPIError as exc:
        return _json_error(502, "REMOTE_API_ERROR", str(exc))
    except Exception as exc:
        return _json_error(502, "REMOTE_TEST_FAILED", str(exc))


__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
