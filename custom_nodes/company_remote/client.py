from __future__ import annotations

import base64
import json
import mimetypes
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

from .config_store import RemoteMediaConfig


class CompanyRemoteAPIError(RuntimeError):
    pass


def generate_image(
    config: RemoteMediaConfig,
    *,
    operation: str,
    prompt: str,
    model: str = "",
    negative_prompt: str = "",
    width: int = 1024,
    height: int = 1024,
    seed: int = 0,
    max_images: int = 1,
    reference_images: list[Any] | None = None,
    extra_values: dict[str, Any] | None = None,
) -> tuple[Any, str]:
    values = _base_values(
        operation=operation,
        output_type="image",
        prompt=prompt,
        model=model,
        negative_prompt=negative_prompt,
        width=width,
        height=height,
        seed=seed,
        max_images=max_images,
        **(extra_values or {}),
    )
    payload = _build_payload(config, values=values, images={"reference_images": reference_images or []})
    response_data = _submit(config, payload)
    url = _resolve_result_url(config, response_data, output_type="image")
    path = _download_file(url, config=config, output_type="image")
    return _load_image_tensor(path), path


def generate_video(
    config: RemoteMediaConfig,
    *,
    operation: str,
    prompt: str,
    model: str = "",
    negative_prompt: str = "",
    width: int = 1280,
    height: int = 720,
    resolution: str = "720p",
    ratio: str = "16:9",
    duration: float = 5.0,
    fps: int = 24,
    seed: int = 0,
    image: Any = None,
    first_frame: Any = None,
    last_frame: Any = None,
    reference_images: list[Any] | None = None,
    reference_video: Any = None,
    reference_videos: list[Any] | None = None,
    reference_video_url: str = "",
    extra_values: dict[str, Any] | None = None,
) -> tuple[Any, str]:
    values = _base_values(
        operation=operation,
        output_type="video",
        prompt=prompt,
        model=model,
        negative_prompt=negative_prompt,
        width=width,
        height=height,
        resolution=resolution,
        ratio=ratio,
        duration=duration,
        fps=fps,
        seed=seed,
        reference_video_url=reference_video_url,
        **(extra_values or {}),
    )
    images = {
        "image": image,
        "first_frame": first_frame,
        "last_frame": last_frame,
        "reference_images": reference_images or [],
    }
    videos = {"reference_video": reference_video, "reference_videos": reference_videos or []}
    payload = _build_payload(config, values=values, images=images, videos=videos)
    response_data = _submit(config, payload)
    url = _resolve_result_url(config, response_data, output_type="video")
    path = _download_file(url, config=config, output_type="video")
    return InputImpl.VideoFromFile(path), path


def test_connection(config: RemoteMediaConfig) -> dict[str, Any]:
    path = config.test_path or config.submit_path
    url = _join_url(config.base_url, path)
    headers = _build_headers(config)
    response = requests.get(url, headers=headers, timeout=min(config.timeout_seconds, 30))
    return {"ok": response.ok, "status": response.status_code, "body": _safe_response_text(response)}


def _base_values(**kwargs: Any) -> dict[str, Any]:
    return {key: value for key, value in kwargs.items() if value is not None}


def _submit(config: RemoteMediaConfig, payload: dict[str, Any]) -> Any:
    headers = _build_headers(config)
    submit_url = _join_url(config.base_url, config.submit_path)
    if config.method == "GET":
        return _request_json("GET", submit_url, headers=headers, params=payload, timeout=config.timeout_seconds)
    return _request_json("POST", submit_url, headers=headers, json_body=payload, timeout=config.timeout_seconds)


def _resolve_result_url(config: RemoteMediaConfig, response_data: Any, *, output_type: str) -> str:
    url_paths = [config.response_image_url_path if output_type == "image" else config.response_video_url_path]
    url_paths.append(config.response_result_url_path)
    for path in url_paths:
        result_url = _extract_first_string(response_data, path)
        if result_url:
            return result_url

    if config.poll_enabled:
        task_id = _extract_first_string(response_data, config.response_task_id_path)
        if not task_id:
            raise CompanyRemoteAPIError(
                f"Response did not contain result url paths {url_paths} or task id path '{config.response_task_id_path}'."
            )
        return _poll_for_result(config, task_id=task_id, output_type=output_type)

    raise CompanyRemoteAPIError(f"Response did not contain result url paths {url_paths}.")


def _build_payload(
    config: RemoteMediaConfig,
    *,
    values: dict[str, Any],
    images: dict[str, Any] | None = None,
    videos: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = _deep_copy_json(config.request_template)
    payload = _render_template(payload, values)

    for key, value in values.items():
        if value not in (None, "") and key not in payload:
            payload[key] = value

    images = images or {}
    single_image = images.get("image")
    if single_image is not None and config.image_field and config.image_field not in payload:
        payload[config.image_field] = _image_to_data_uri(single_image, config.image_format)

    first_frame = images.get("first_frame")
    if first_frame is not None and config.first_frame_field and config.first_frame_field not in payload:
        payload[config.first_frame_field] = _image_to_data_uri(first_frame, config.image_format)

    last_frame = images.get("last_frame")
    if last_frame is not None and config.last_frame_field and config.last_frame_field not in payload:
        payload[config.last_frame_field] = _image_to_data_uri(last_frame, config.image_format)

    reference_images = [img for img in images.get("reference_images", []) if img is not None]
    if reference_images:
        encoded_images = [_image_to_data_uri(img, config.image_format) for img in reference_images]
        if config.reference_images_field and config.reference_images_field not in payload:
            payload[config.reference_images_field] = encoded_images
        if config.images_field and config.images_field not in payload:
            payload[config.images_field] = encoded_images

    videos = videos or {}
    reference_video = videos.get("reference_video")
    if reference_video is not None:
        encoded_video = _video_to_data_uri(reference_video)
        if config.video_field and config.video_field not in payload:
            payload[config.video_field] = encoded_video
        if config.reference_videos_field and config.reference_videos_field not in payload:
            payload[config.reference_videos_field] = [encoded_video]

    reference_videos = [vid for vid in videos.get("reference_videos", []) if vid is not None]
    if reference_videos:
        encoded_videos = [_video_to_data_uri(vid) for vid in reference_videos]
        if config.video_field and config.video_field not in payload:
            payload[config.video_field] = encoded_videos[0]
        if config.reference_videos_field and config.reference_videos_field not in payload:
            payload[config.reference_videos_field] = encoded_videos

    return payload


def _build_headers(config: RemoteMediaConfig) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if config.method != "GET":
        headers["Content-Type"] = "application/json"
    headers.update({str(k): str(v) for k, v in config.extra_headers.items() if str(k).strip()})
    api_key = config.get_api_key()
    if api_key and config.auth_header:
        value = api_key
        if config.auth_prefix:
            value = f"{config.auth_prefix.strip()} {api_key}"
        headers[config.auth_header] = value
    return headers


def _poll_for_result(config: RemoteMediaConfig, *, task_id: str, output_type: str) -> str:
    headers = _build_headers(config)
    url_paths = [config.response_image_url_path if output_type == "image" else config.response_video_url_path]
    url_paths.append(config.response_result_url_path)
    for _ in range(config.max_poll_attempts):
        time.sleep(config.poll_interval_seconds)
        path = config.poll_path_template.format(task_id=urllib.parse.quote(task_id, safe=""))
        response_data = _request_json("GET", _join_url(config.base_url, path), headers=headers, timeout=config.timeout_seconds)
        status = _extract_first_string(response_data, config.response_status_path).lower()
        if status in config.failure_statuses:
            raise CompanyRemoteAPIError(f"Remote task failed with status '{status}': {response_data}")
        for url_path in url_paths:
            result_url = _extract_first_string(response_data, url_path)
            if result_url and (not status or status in config.success_statuses):
                return result_url
    raise CompanyRemoteAPIError("Remote task timed out while polling.")


def _request_json(method: str, url: str, *, headers: dict[str, str], timeout: int, params=None, json_body=None) -> Any:
    try:
        response = requests.request(method, url, headers=headers, params=params, json=json_body, timeout=timeout)
    except requests.RequestException as exc:
        raise CompanyRemoteAPIError(f"Remote request failed: {exc}") from exc
    if not response.ok:
        raise CompanyRemoteAPIError(f"Remote request failed with HTTP {response.status_code}: {_safe_response_text(response)}")
    try:
        return response.json()
    except ValueError as exc:
        raise CompanyRemoteAPIError(f"Remote response is not JSON: {_safe_response_text(response)}") from exc


def _download_file(url_or_data_uri: str, *, config: RemoteMediaConfig, output_type: str) -> str:
    output_root = folder_paths.get_output_directory()
    output_dir = os.path.join(output_root, "company_remote")
    os.makedirs(output_dir, exist_ok=True)

    if url_or_data_uri.startswith("data:"):
        header, encoded = url_or_data_uri.split(",", 1)
        content = base64.b64decode(encoded)
        content_type = header.split(";", 1)[0].removeprefix("data:")
        extension = _extension_from_content(output_type, "", content_type)
        path = os.path.join(output_dir, f"company_remote_{output_type}_{int(time.time() * 1000)}{extension}")
        with open(path, "wb") as f:
            f.write(content)
        return path

    url = url_or_data_uri if url_or_data_uri.startswith(("http://", "https://")) else _join_url(config.base_url, url_or_data_uri)
    request_headers = _build_headers(config) if url.startswith(config.base_url) else {}
    try:
        response = requests.get(url, headers=request_headers, timeout=config.timeout_seconds, stream=True)
    except requests.RequestException as exc:
        raise CompanyRemoteAPIError(f"Result download failed: {exc}") from exc
    if not response.ok:
        raise CompanyRemoteAPIError(f"Result download failed with HTTP {response.status_code}: {_safe_response_text(response)}")

    extension = _extension_from_content(output_type, url_or_data_uri, response.headers.get("Content-Type", ""))
    path = os.path.join(output_dir, f"company_remote_{output_type}_{int(time.time() * 1000)}{extension}")
    with open(path, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
    return path


def _load_image_tensor(path: str):
    with Image.open(path) as img:
        img = img.convert("RGB")
        array = np.asarray(img).astype(np.float32) / 255.0
    try:
        import torch
        return torch.from_numpy(array)[None,]
    except ImportError as exc:
        raise CompanyRemoteAPIError("torch is required to return IMAGE tensors") from exc


def _image_to_data_uri(image: Any, image_format: str) -> str:
    frame = image[0] if getattr(image, "ndim", 0) == 4 else image
    if hasattr(frame, "detach"):
        frame = frame.detach()
    if hasattr(frame, "cpu"):
        frame = frame.cpu()
    array = np.clip(255.0 * np.asarray(frame), 0, 255).astype(np.uint8)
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


def _video_to_data_uri(video: Any) -> str:
    source = video.get_stream_source() if hasattr(video, "get_stream_source") else video
    if isinstance(source, BytesIO):
        source.seek(0)
        content = source.read()
        source.seek(0)
        mime = "video/mp4"
    elif isinstance(source, str):
        with open(source, "rb") as f:
            content = f.read()
        mime = mimetypes.guess_type(source)[0] or "video/mp4"
    else:
        raise CompanyRemoteAPIError("reference_video must be a Comfy VIDEO input or a file-like object")
    return f"data:{mime};base64,{base64.b64encode(content).decode('ascii')}"


def _extract_first_string(data: Any, path: str) -> str:
    value = _extract_value(data, path)
    if isinstance(value, list):
        for item in value:
            if item not in (None, ""):
                return str(item)
        return ""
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
        for key, replacement in variables.items():
            if value == "{" + key + "}":
                return "" if replacement is None else replacement
        out = value
        for key, replacement in variables.items():
            if isinstance(replacement, (dict, list)):
                continue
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


def _extension_from_content(output_type: str, url: str, content_type: str) -> str:
    path_ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    if output_type == "image":
        if path_ext in {".png", ".jpg", ".jpeg", ".webp"}:
            return path_ext
        if "jpeg" in content_type:
            return ".jpg"
        if "webp" in content_type:
            return ".webp"
        return ".png"
    if path_ext in {".mp4", ".webm", ".mov", ".mkv"}:
        return path_ext
    if "webm" in content_type:
        return ".webm"
    if "quicktime" in content_type:
        return ".mov"
    return ".mp4"


def _safe_response_text(response: requests.Response) -> str:
    text = response.text or ""
    return text[:2000]
