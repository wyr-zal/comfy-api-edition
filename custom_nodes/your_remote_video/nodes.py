from __future__ import annotations

from .client import generate_video
from .config_store import ConfigError, get_config, get_config_names


def _config_combo() -> tuple[list[str], dict]:
    return (get_config_names(), {"tooltip": "Remote video API configuration managed from the Remote Video API settings panel."})


class RemoteTextToVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "Remote Video API"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate a video by calling a configurable remote text-to-video API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
                "width": ("INT", {"default": 1280, "min": 64, "max": 8192, "step": 8}),
                "height": ("INT", {"default": 720, "min": 64, "max": 8192, "step": 8}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 600.0, "step": 0.1}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 240, "step": 1}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            }
        }

    def generate(self, config_name, prompt, negative_prompt, width, height, duration, fps, seed):
        config = _load_config_or_raise(config_name)
        video, path = generate_video(
            config,
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            duration=duration,
            fps=fps,
            seed=seed,
        )
        return (video, path)


class RemoteImageToVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "Remote Video API"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate a video by calling a configurable remote image-to-video API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "image": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
                "width": ("INT", {"default": 1280, "min": 64, "max": 8192, "step": 8}),
                "height": ("INT", {"default": 720, "min": 64, "max": 8192, "step": 8}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 600.0, "step": 0.1}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 240, "step": 1}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            }
        }

    def generate(self, config_name, image, prompt, negative_prompt, width, height, duration, fps, seed):
        config = _load_config_or_raise(config_name)
        video, path = generate_video(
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
        return (video, path)


def _load_config_or_raise(config_name):
    try:
        return get_config(config_name)
    except ConfigError as exc:
        raise ValueError(
            f"Remote video API config '{config_name}' is not available. "
            "Open the Remote Video API settings panel, add a config, then refresh node definitions."
        ) from exc


NODE_CLASS_MAPPINGS = {
    "RemoteTextToVideoAPI": RemoteTextToVideo,
    "RemoteImageToVideoAPI": RemoteImageToVideo,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "RemoteTextToVideoAPI": "Remote API Text to Video",
    "RemoteImageToVideoAPI": "Remote API Image to Video",
}
