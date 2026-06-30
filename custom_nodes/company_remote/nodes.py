from __future__ import annotations

from .client import generate_image, generate_video
from .config_store import ConfigError, get_config, get_config_names


_RATIO_OPTIONS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive"]
_RESOLUTION_OPTIONS = ["480p", "720p", "1080p"]
_IMAGE_SIZE_OPTIONS = ["1024x1024", "1328x1328", "2048x2048", "2304x1728", "1728x2304", "4096x4096", "custom"]


def _config_combo() -> tuple[list[str], dict]:
    return (get_config_names(), {"tooltip": "Company remote subscription configuration managed from the Company Remote settings panel."})


def _parse_size(size_preset: str, width: int, height: int) -> tuple[int, int]:
    if size_preset and size_preset != "custom" and "x" in size_preset:
        try:
            w, h = size_preset.lower().split("x", 1)
            return int(w), int(h)
        except ValueError:
            pass
    return width, height


def _load_config_or_raise(config_name):
    try:
        return get_config(config_name)
    except ConfigError as exc:
        raise ValueError(
            f"Company remote config '{config_name}' is not available. "
            "Open the Company Remote settings panel, add a config, then refresh node definitions."
        ) from exc


class CompanySeedreamImage:
    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("image", "image_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/image/Seedream"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate or edit images through a configurable company remote Seedream-style subscription API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["seedream 5.0 lite", "seedream-4-5", "seedream-4-0", "custom"], {"default": "seedream 5.0 lite"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "size_preset": (_IMAGE_SIZE_OPTIONS, {"default": "2048x2048"}),
                "width": ("INT", {"default": 2048, "min": 64, "max": 8192, "step": 8}),
                "height": ("INT", {"default": 2048, "min": 64, "max": 8192, "step": 8}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
                "max_images": ("INT", {"default": 1, "min": 1, "max": 14, "step": 1}),
            },
            "optional": {
                "reference_image_1": ("IMAGE",),
                "reference_image_2": ("IMAGE",),
                "reference_image_3": ("IMAGE",),
                "reference_image_4": ("IMAGE",),
            },
        }

    def generate(self, config_name, model, prompt, size_preset, width, height, seed, max_images, **kwargs):
        config = _load_config_or_raise(config_name)
        width, height = _parse_size(size_preset, width, height)
        reference_images = [kwargs.get(f"reference_image_{i}") for i in range(1, 5) if kwargs.get(f"reference_image_{i}") is not None]
        return generate_image(
            config,
            operation="seedream_image",
            model=model,
            prompt=prompt,
            width=width,
            height=height,
            seed=seed,
            max_images=max_images,
            reference_images=reference_images,
            extra_values={"size_preset": size_preset},
        )


class CompanySeedance2TextToVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/Seedance"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate video from text through a configurable company remote Seedance 2.0-style API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["Seedance 2.0", "Seedance 2.0 Fast", "custom"], {"default": "Seedance 2.0"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (_RESOLUTION_OPTIONS, {"default": "720p"}),
                "ratio": (_RATIO_OPTIONS, {"default": "16:9"}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 120, "step": 1}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, prompt, resolution, ratio, duration, fps, seed, negative_prompt=""):
        config = _load_config_or_raise(config_name)
        return generate_video(
            config,
            operation="seedance2_text_to_video",
            model=model,
            prompt=prompt,
            negative_prompt=negative_prompt,
            resolution=resolution,
            ratio=ratio,
            duration=duration,
            fps=fps,
            seed=seed,
        )


class CompanySeedance2FirstLastFrame:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/Seedance"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate video from first and optional last frame through a Seedance 2.0-style company API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["Seedance 2.0", "Seedance 2.0 Fast", "custom"], {"default": "Seedance 2.0"}),
                "first_frame": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (_RESOLUTION_OPTIONS, {"default": "720p"}),
                "ratio": (_RATIO_OPTIONS, {"default": "adaptive"}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 120, "step": 1}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "last_frame": ("IMAGE",),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, first_frame, prompt, resolution, ratio, duration, fps, seed, last_frame=None, negative_prompt=""):
        config = _load_config_or_raise(config_name)
        return generate_video(
            config,
            operation="seedance2_first_last_frame",
            model=model,
            prompt=prompt,
            negative_prompt=negative_prompt,
            resolution=resolution,
            ratio=ratio,
            duration=duration,
            fps=fps,
            seed=seed,
            first_frame=first_frame,
            last_frame=last_frame,
        )


class CompanySeedance2ReferenceVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/Seedance"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate, edit, or extend video through a Seedance 2.0-style company API with reference images/video."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["Seedance 2.0", "Seedance 2.0 Fast", "custom"], {"default": "Seedance 2.0"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "resolution": (_RESOLUTION_OPTIONS, {"default": "720p"}),
                "ratio": (_RATIO_OPTIONS, {"default": "adaptive"}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "fps": ("INT", {"default": 24, "min": 1, "max": 120, "step": 1}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "reference_image_1": ("IMAGE",),
                "reference_image_2": ("IMAGE",),
                "reference_image_3": ("IMAGE",),
                "reference_video": ("VIDEO",),
                "reference_video_url": ("STRING", {"default": ""}),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, prompt, resolution, ratio, duration, fps, seed, **kwargs):
        config = _load_config_or_raise(config_name)
        reference_images = [kwargs.get(f"reference_image_{i}") for i in range(1, 4) if kwargs.get(f"reference_image_{i}") is not None]
        return generate_video(
            config,
            operation="seedance2_reference_video",
            model=model,
            prompt=prompt,
            negative_prompt=kwargs.get("negative_prompt", ""),
            resolution=resolution,
            ratio=ratio,
            duration=duration,
            fps=fps,
            seed=seed,
            reference_images=reference_images,
            reference_video=kwargs.get("reference_video"),
            reference_video_url=kwargs.get("reference_video_url", ""),
        )


class CompanyKlingImageToVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/Kling"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate video from image through a configurable company remote Kling-style API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["Kling 3.0", "Kling 2.6", "Kling 2.1", "custom"], {"default": "Kling 3.0"}),
                "image": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "ratio": (_RATIO_OPTIONS, {"default": "adaptive"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, image, prompt, duration, ratio, seed, negative_prompt=""):
        config = _load_config_or_raise(config_name)
        return generate_video(config, operation="kling_image_to_video", model=model, image=image, prompt=prompt, negative_prompt=negative_prompt, duration=duration, ratio=ratio, seed=seed)


class CompanyViduImageToVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/Vidu"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate video from image through a configurable company remote Vidu-style API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["Vidu Q3", "Vidu2", "Vidu", "custom"], {"default": "Vidu Q3"}),
                "image": ("IMAGE",),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "ratio": (_RATIO_OPTIONS, {"default": "adaptive"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, image, prompt, duration, ratio, seed, negative_prompt=""):
        config = _load_config_or_raise(config_name)
        return generate_video(config, operation="vidu_image_to_video", model=model, image=image, prompt=prompt, negative_prompt=negative_prompt, duration=duration, ratio=ratio, seed=seed)


class CompanyMiniMaxHailuoVideo:
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "video_path")
    FUNCTION = "generate"
    CATEGORY = "company-remote/video/MiniMax"
    OUTPUT_NODE = True
    DESCRIPTION = "Generate text-to-video or image-to-video through a configurable MiniMax/Hailuo-style company API."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "config_name": _config_combo(),
                "model": (["MiniMax Hailuo", "MiniMax", "custom"], {"default": "MiniMax Hailuo"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration": ("FLOAT", {"default": 5.0, "min": 0.1, "max": 60.0, "step": 0.1}),
                "ratio": (_RATIO_OPTIONS, {"default": "16:9"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2**31 - 1, "step": 1}),
            },
            "optional": {
                "image": ("IMAGE",),
                "negative_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    def generate(self, config_name, model, prompt, duration, ratio, seed, image=None, negative_prompt=""):
        config = _load_config_or_raise(config_name)
        operation = "minimax_hailuo_image_to_video" if image is not None else "minimax_hailuo_text_to_video"
        return generate_video(config, operation=operation, model=model, image=image, prompt=prompt, negative_prompt=negative_prompt, duration=duration, ratio=ratio, seed=seed)


NODE_CLASS_MAPPINGS = {
    "CompanySeedreamImage": CompanySeedreamImage,
    "CompanySeedance2TextToVideo": CompanySeedance2TextToVideo,
    "CompanySeedance2FirstLastFrame": CompanySeedance2FirstLastFrame,
    "CompanySeedance2ReferenceVideo": CompanySeedance2ReferenceVideo,
    "CompanyKlingImageToVideo": CompanyKlingImageToVideo,
    "CompanyViduImageToVideo": CompanyViduImageToVideo,
    "CompanyMiniMaxHailuoVideo": CompanyMiniMaxHailuoVideo,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "CompanySeedreamImage": "Company Seedream Image",
    "CompanySeedance2TextToVideo": "Company Seedance 2.0 Text to Video",
    "CompanySeedance2FirstLastFrame": "Company Seedance 2.0 First/Last Frame",
    "CompanySeedance2ReferenceVideo": "Company Seedance 2.0 Reference Video",
    "CompanyKlingImageToVideo": "Company Kling Image to Video",
    "CompanyViduImageToVideo": "Company Vidu Image to Video",
    "CompanyMiniMaxHailuoVideo": "Company MiniMax/Hailuo Video",
}
