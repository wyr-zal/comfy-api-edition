from __future__ import annotations

import base64
import json
import os
import time
import urllib.parse
from io import BytesIO
from typing import Any

import numpy as np
import requests
from PIL import Image

import folder_paths
from comfy_api.latest import InputImpl

from .config_store import RemoteVideoConfig


class RemoteVideoAPIError(RuntimeError):
    pass


def generate_video(
    config: RemoteVideoConfig,
    *,
    prompt: str,
    negative_prompt: str = "",
    width: int = 1280,
    height: int = 720,
    duration: float = 5.0,
    fps: int = 24,
    seed: int = 0,
    image: Any = None,
) -> tuple[Any, str]:
    payload = _build_payload(
        config,
        prompt=prompt,
        negative_prompt=negative_prompt,
        width=width,
        height=height,
        duration=duration,
        fps=fps,
        seed=seed,
        image=image,
    )
    headers = _build_headers(config)
    submit_url = _join_url(config.base_url, config.submit_path)

    if config.method == "GET":
        response_data = _request_json("GET", submit_url, headers=headers, params=payload, timeout=config.timeout_seconds)
    else:
        response_data = _request_json("POST", submit_url, headers=headers, json_body=payload, timeout=config.timeout_seconds)

    video_url = _extract_string(response_data, config.response_video_url_path)
    if not video_url and config.poll_enabled:
        task_id = _extract_string(response_data, config.response_task_id_path)
        if not task_id:
            raise RemoteVideoAPIError(
                f"Response did not contain video url path '{config.response_video_url_path}' or task id path '{config.response_task_id_path}'."
            )
        video_url = _poll_for_video(config, headers=headers, task_id=task_id)

    if not video_url:
        raise RemoteVideoAPIError(f"Response did not contain video url path '{config.response_video_url_path}'.")

    output_path = _download_video(video_url, config=config, headers=headers)
    return InputImpl.VideoFromFile(output_path), output_path


def test_connection(config: RemoteVideoConfig) -> dict[str, Any]:
    path = config.test_path or config.submit_path
    url = _join_url(config.base_url, path)
    headers = _build_headers(config)
    response = requests.get(url, headers=headers, timeout=min(config.timeout_seconds, 30))
    return {
        "ok": response.ok,
        "status": response.status_code,
        "body": _safe_response_text(response),
    }


def _build_payload(config: RemoteVideoConfig, **values: Any) -> dict[str, Any]:
    payload = _deep_copy_json(config.request_template)
    defaults = {
        "prompt": values.get("prompt", ""),
        "negative_prompt": values.get("negative_prompt", ""),
        "width": values.get("width"),
        "height": values.get("height"),
        "duration": values.get("duration"),
        "fps": values.get("fps"),
        "seed": values.get("seed"),
    }
    payload = _render_template(payload, defaults)
    for key, value in defaults.items():
        if value not in (None, "") and key not in payload:
            payload[key] = value
    if values.get("image") is not None:
        payload[config.image_field or "image"] = _image_to_data_uri(values["image"], config.image_format)
    return payload


def _build_headers(config: RemoteVideoConfig) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    headers.update({str(k): str(v) for k, v in config.extra_headers.items() if str(k).strip()})
    api_key = config.get_api_key()
    if api_key and config.auth_header:
        value = api_key
        if config.auth_prefix:
            value = f"{config.auth_prefix.strip()} {api_key}"
        headers[config.auth_header] = value
    return headers


def _poll_for_video(config: RemoteVideoConfig, *, headers: dict[str, str], task_id: str) -> str:
    for _ in range(config.max_poll_attempts):
        time.sleep(config.poll_interval_seconds)
        path = config.poll_path_template.format(task_id=urllib.parse.quote(task_id, safe=""))
        response_data = _request_json("GET", _join_url(config.base_url, path), headers=headers, timeout=config.timeout_seconds)
        status = _extract_string(response_data, config.response_status_path).lower()
        if status in config.failure_statuses:
            raise RemoteVideoAPIError(f"Remote video task failed with status '{status}': {response_data}")
        video_url = _extract_string(response_data, config.response_video_url_path)
        if video_url and (not status or status in config.success_statuses):
            return video_url
    raise RemoteVideoAPIError("Remote video task timed out while polling.")


def _request_json(method: str, url: str, *, headers: dict[str, str], timeout: int, params=None, json_body=None) -> Any:
    try:
        response = requests.request(method, url, headers=headers, params=params, json=json_body, timeout=timeout)
    except requests.RequestException as exc:
        raise RemoteVideoAPIError(f"Remote request failed: {exc}") from exc
    if not response.ok:
        raise RemoteVideoAPIError(f"Remote request failed with HTTP {response.status_code}: {_safe_response_text(response)}")
    try:
        return response.json()
    except ValueError as exc:
        raise RemoteVideoAPIError(f"Remote response is not JSON: {_safe_response_text(response)}") from exc


def _download_video(video_url: str, *, config: RemoteVideoConfig, headers: dict[str, str]) -> str:
    url = video_url if video_url.startswith(("http://", "https://")) else _join_url(config.base_url, video_url)
    request_headers = headers if url.startswith(config.base_url) else {}
    try:
        response = requests.get(url, headers=request_headers, timeout=config.timeout_seconds, stream=True)
    except requests.RequestException as exc:
        raise RemoteVideoAPIError(f"Video download failed: {exc}") from exc
    if not response.ok:
        raise RemoteVideoAPIError(f"Video download failed with HTTP {response.status_code}: {_safe_response_text(response)}")

    output_root = folder_paths.get_output_directory()
    output_dir = os.path.join(output_root, "remote_video_api")
    os.makedirs(output_dir, exist_ok=True)
    extension = _extension_from_response(video_url, response.headers.get("Content-Type", ""))
    filename = f"remote_video_{int(time.time() * 1000)}{extension}"
    output_path = os.path.join(output_dir, filename)
    with open(output_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
    return output_path


def _image_to_data_uri(image: Any, image_format: str) -> str:
    frame = image[0] if getattr(image, "ndim", 0) == 4 else image
    array = np.clip(255.0 * frame.cpu().numpy(), 0, 255).astype(np.uint8)
    pil_image = Image.fromarray(array)
    fmt = (image_format or "png").lower()
    if fmt not in {"png", "jpeg", "jpg", "webp"}:
        fmt = "png"
    save_format = "JPEG" if fmt in {"jpg", "jpeg"} else fmt.upper()
    if save_format == "JPEG" and pil_image.mode == "RGBA":
        pil_image = pil_image.convert("RGB")
    buf = BytesIO()
    pil_image.save(buf, format=save_format)
    mime = "image/jpeg" if save_format == "JPEG" else f"image/{fmt}"
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _extract_string(data: Any, path: str) -> str:
    value = _extract_value(data, path)
    if value is None:
        return ""
    return str(value)


def _extract_value(data: Any, path: str) -> Any:
    if not path:
        return None
    value = data
    for part in path.split("."):
        if value is None:
            return None
        if isinstance(value, list):
            try:
                value = value[int(part)]
            except (ValueError, IndexError):
                return None
        elif isinstance(value, dict):
            value = value.get(part)
        else:
            return None
    return value


def _render_template(value: Any, variables: dict[str, Any]) -> Any:
    if isinstance(value, str):
        out = value
        for key, replacement in variables.items():
            out = out.replace("{" + key + "}", "" if replacement is None else str(replacement))
        return out
    if isinstance(value, list):
        return [_render_template(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: _render_template(item, variables) for key, item in value.items()}
    return value


def _deep_copy_json(value: Any) -> Any:
    return json.loads(json.dumps(value or {}))


def _join_url(base_url: str, path: str) -> str:
    return base_url.rstrip("/") + "/" + path.lstrip("/")


def _extension_from_response(video_url: str, content_type: str) -> str:
    path = urllib.parse.urlparse(video_url).path
    ext = os.path.splitext(path)[1].lower()
    if ext in {".mp4", ".webm", ".mov", ".mkv"}:
        return ext
    if "webm" in content_type:
        return ".webm"
    if "quicktime" in content_type:
        return ".mov"
    return ".mp4"


def _safe_response_text(response: requests.Response) -> str:
    text = response.text or ""
    return text[:2000]
