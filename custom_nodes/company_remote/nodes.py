from __future__ import annotations

from typing import Any

from comfy_api.latest import IO

from .client import generate_image, generate_video
from .config_store import ConfigError, get_config, load_configs


SEEDREAM_MODEL_OPTIONS = [
    "seedream 5.0 lite",
    "seedream-4-5-251128",
    "seedream-4-0-250828",
]

SEEDREAM_PRESETS = [
    ("2048x2048 (1:1)", 2048, 2048),
    ("2304x1728 (4:3)", 2304, 1728),
    ("1728x2304 (3:4)", 1728, 2304),
    ("2560x1440 (16:9)", 2560, 1440),
    ("1440x2560 (9:16)", 1440, 2560),
    ("2496x1664 (3:2)", 2496, 1664),
    ("1664x2496 (2:3)", 1664, 2496),
    ("3024x1296 (21:9)", 3024, 1296),
    ("3072x3072 (1:1)", 3072, 3072),
    ("4096x4096 (1:1)", 4096, 4096),
    ("Custom", None, None),
]

SEEDANCE_MODEL_OPTIONS = [
    ("Seedance 2.0", ["480p", "720p", "1080p"]),
    ("Seedance 2.0 Fast", ["480p", "720p"]),
]

RATIO_OPTIONS = ["16:9", "4:3", "1:1", "3:4", "9:16", "21:9", "adaptive"]
KLING_MODEL_OPTIONS = [
    "kling-v2-master",
    "kling-v2-5-turbo",
    "kling-v2-1-master",
    "kling-v2-1",
    "kling-v1-6",
]
KLING_MODE_OPTIONS = ["std", "pro"]
KLING_DURATION_OPTIONS = ["5", "10"]
KLING_ASPECT_RATIO_OPTIONS = ["16:9", "9:16", "1:1"]

PROVIDER_ALIASES = {
    "seedream": ["seedream", "seedream_image", "bytedance_seedream"],
    "seedance2": ["seedance2", "seedance", "seedance_2", "seedance 2.0", "bytedance_seedance"],
    "kling": ["kling", "kling_image_to_video"],
    "vidu": ["vidu", "viduq3", "vidu_q3"],
    "minimax_hailuo": ["minimax_hailuo", "minimax", "hailuo", "minimax-hailuo"],
}


def _available_config_names() -> list[str]:
    return [str(item.get("name") or "") for item in load_configs(include_secret=False) if item.get("name")]


def _load_provider_config(provider: str):
    names = _available_config_names()
    lowered = {name.lower(): name for name in names}
    candidates = [*PROVIDER_ALIASES.get(provider, [provider]), "default"]
    for candidate in candidates:
        actual_name = lowered.get(candidate.lower())
        if actual_name:
            try:
                return get_config(actual_name)
            except ConfigError:
                break
    if len(names) == 1:
        return get_config(names[0])
    expected = "、".join(candidates)
    raise ValueError(
        f"Company Remote 未找到 {provider} 配置。请在 Company Remote 配置面板中创建 “{expected}” 之一，"
        "或只保留一个通用配置供所有公司节点使用。"
    )


def _parse_seedream_size(size_preset: str, width: int, height: int) -> tuple[int, int]:
    for label, preset_width, preset_height in SEEDREAM_PRESETS:
        if label == size_preset and preset_width and preset_height:
            return int(preset_width), int(preset_height)
    return int(width), int(height)


def _seedance2_text_inputs(resolutions: list[str], default_ratio: str = "16:9") -> list[Any]:
    return [
        IO.String.Input(
            "prompt",
            display_name="提示词",
            multiline=True,
            default="",
            tooltip="Text prompt for video generation.",
        ),
        IO.Combo.Input(
            "resolution",
            options=resolutions,
            display_name="分辨率",
            tooltip="Resolution of the output video.",
        ),
        IO.Combo.Input(
            "ratio",
            options=RATIO_OPTIONS,
            display_name="比例",
            default=default_ratio,
            tooltip="Aspect ratio of the output video.",
        ),
        IO.Int.Input(
            "duration",
            display_name="时长",
            default=7,
            min=4,
            max=15,
            step=1,
            tooltip="Duration of the output video in seconds (4-15).",
            display_mode=IO.NumberDisplay.slider,
        ),
        IO.Boolean.Input(
            "generate_audio",
            display_name="生成音频",
            default=True,
            tooltip="Enable audio generation for the output video.",
        ),
    ]


def _seedance2_reference_inputs(resolutions: list[str], default_ratio: str = "adaptive") -> list[Any]:
    return [
        *_seedance2_text_inputs(resolutions, default_ratio=default_ratio),
        IO.Autogrow.Input(
            "reference_images",
            display_name="参考图片",
            template=IO.Autogrow.TemplateNames(
                IO.Image.Input("reference_image", display_name="参考图"),
                names=[f"image_{index}" for index in range(1, 10)],
                min=0,
            ),
        ),
        IO.Autogrow.Input(
            "reference_videos",
            display_name="参考视频",
            template=IO.Autogrow.TemplateNames(
                IO.Video.Input("reference_video", display_name="参考视频"),
                names=[f"video_{index}" for index in range(1, 4)],
                min=0,
            ),
        ),
        IO.Boolean.Input(
            "auto_downscale",
            display_name="自动降采样",
            default=True,
            optional=True,
            tooltip="Pass-through option for subscription platforms that support automatic reference video downscale.",
        ),
        IO.Boolean.Input(
            "auto_upscale",
            display_name="自动升采样",
            default=False,
            optional=True,
            advanced=True,
            tooltip="Pass-through option for subscription platforms that support automatic reference video upscale.",
        ),
        IO.Autogrow.Input(
            "reference_assets",
            display_name="资源 ID",
            template=IO.Autogrow.TemplateNames(
                IO.String.Input("reference_asset", display_name="资源 ID"),
                names=[f"asset_{index}" for index in range(1, 10)],
                min=0,
            ),
        ),
    ]


def _dynamic_seedance_options(input_factory, *, default_ratio: str = "16:9") -> list[IO.DynamicCombo.Option]:
    return [
        IO.DynamicCombo.Option(label, input_factory(resolutions, default_ratio=default_ratio))
        for label, resolutions in SEEDANCE_MODEL_OPTIONS
    ]


def _dict_values(data: Any) -> list[Any]:
    if isinstance(data, dict):
        return [value for value in data.values() if value not in (None, "")]
    if isinstance(data, list):
        return [value for value in data if value not in (None, "")]
    return []


class CompanySeedreamImage(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="CompanySeedreamImage",
            display_name="公司 Seedream 图片生成 / 编辑",
            category="company-remote/image/Seedream",
            description="公司远程订阅 Seedream 风格图片生成 / 编辑节点，请求发送到可配置的公司接口。",
            search_aliases=["Company Seedream 4.5 & 5.0", "Seedream Image"],
            inputs=[
                IO.Combo.Input("model", options=SEEDREAM_MODEL_OPTIONS, display_name="模型"),
                IO.String.Input(
                    "prompt",
                    display_name="提示词",
                    multiline=True,
                    default="",
                    tooltip="Text prompt for creating or editing an image.",
                ),
                IO.Image.Input(
                    "image",
                    display_name="图片",
                    tooltip="Input image(s) for image-to-image generation. Reference image(s) for single or multi-reference generation.",
                    optional=True,
                ),
                IO.Combo.Input(
                    "size_preset",
                    options=[label for label, _, _ in SEEDREAM_PRESETS],
                    display_name="尺寸",
                    tooltip="Pick a recommended size. Select Custom to use the width and height below.",
                ),
                IO.Int.Input(
                    "width",
                    display_name="自定义宽度",
                    default=2048,
                    min=1024,
                    max=6240,
                    step=2,
                    tooltip="Custom width for image. Value is working only if size_preset is set to Custom.",
                    optional=True,
                ),
                IO.Int.Input(
                    "height",
                    display_name="自定义高度",
                    default=2048,
                    min=1024,
                    max=4992,
                    step=2,
                    tooltip="Custom height for image. Value is working only if size_preset is set to Custom.",
                    optional=True,
                ),
                IO.Combo.Input(
                    "sequential_image_generation",
                    options=["disabled", "auto"],
                    display_name="连续出图",
                    tooltip="Group image generation mode. disabled generates a single image; auto lets the model generate related images.",
                    optional=True,
                ),
                IO.Int.Input(
                    "max_images",
                    display_name="数量",
                    default=1,
                    min=1,
                    max=15,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    tooltip="Maximum number of images to generate when sequential_image_generation='auto'.",
                    optional=True,
                ),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=0,
                    min=0,
                    max=2147483647,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    control_after_generate=True,
                    tooltip="Seed to use for generation.",
                    optional=True,
                ),
                IO.Boolean.Input(
                    "watermark",
                    display_name="水印",
                    default=False,
                    tooltip='Whether to add an "AI generated" watermark to the image, if supported by the configured API.',
                    optional=True,
                    advanced=True,
                ),
                IO.Boolean.Input(
                    "fail_on_partial",
                    display_name="部分失败时中断",
                    default=True,
                    tooltip="Pass-through flag for platforms that can return partial image batches.",
                    optional=True,
                    advanced=True,
                ),
            ],
            outputs=[IO.Image.Output(display_name="图片"), IO.String.Output(display_name="图片路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(
        cls,
        model: str,
        prompt: str,
        image: Any = None,
        size_preset: str = SEEDREAM_PRESETS[0][0],
        width: int = 2048,
        height: int = 2048,
        sequential_image_generation: str = "disabled",
        max_images: int = 1,
        seed: int = 0,
        watermark: bool = False,
        fail_on_partial: bool = True,
    ):
        final_width, final_height = _parse_seedream_size(size_preset, width, height)
        return generate_image(
            _load_provider_config("seedream"),
            operation="seedream_image",
            model=model,
            prompt=prompt,
            width=final_width,
            height=final_height,
            seed=seed,
            max_images=max_images,
            reference_images=[image] if image is not None else [],
            extra_values={
                "size_preset": size_preset,
                "sequential_image_generation": sequential_image_generation,
                "watermark": watermark,
                "fail_on_partial": fail_on_partial,
            },
        )


class CompanySeedance2TextToVideo(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="CompanySeedance2TextToVideo",
            display_name="公司 Seedance 2.0 文生视频",
            category="company-remote/video/Seedance",
            description="公司远程订阅 Seedance 2.0 文生视频节点。",
            search_aliases=["Company Seedance 2.0 Text to Video", "Seedance Text to Video"],
            inputs=[
                IO.DynamicCombo.Input(
                    "model",
                    options=_dynamic_seedance_options(_seedance2_text_inputs),
                    display_name="模型",
                    tooltip="Seedance 2.0 for maximum quality; Seedance 2.0 Fast for speed optimization.",
                ),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=0,
                    min=0,
                    max=2147483647,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    control_after_generate=True,
                    tooltip="Seed controls whether the node should re-run; results may be non-deterministic depending on provider.",
                ),
                IO.Boolean.Input(
                    "watermark",
                    display_name="水印",
                    default=False,
                    tooltip="Whether to add a watermark to the video, if supported by the configured API.",
                    advanced=True,
                ),
            ],
            outputs=[IO.Video.Output(display_name="视频"), IO.String.Output(display_name="视频路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(cls, model: dict, seed: int = 0, watermark: bool = False):
        return generate_video(
            _load_provider_config("seedance2"),
            operation="seedance2_text_to_video",
            model=model.get("model", "Seedance 2.0"),
            prompt=model.get("prompt", ""),
            resolution=model.get("resolution", "720p"),
            ratio=model.get("ratio", "16:9"),
            duration=model.get("duration", 7),
            seed=seed,
            extra_values={"generate_audio": model.get("generate_audio", True), "watermark": watermark},
        )


class CompanySeedance2FirstLastFrame(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="CompanySeedance2FirstLastFrame",
            display_name="公司 Seedance 2.0 首尾帧视频",
            category="company-remote/video/Seedance",
            description="公司远程订阅 Seedance 2.0 首尾帧视频节点。",
            search_aliases=["Company Seedance 2.0 First-Last-Frame to Video", "Seedance First Last Frame"],
            inputs=[
                IO.DynamicCombo.Input(
                    "model",
                    options=_dynamic_seedance_options(_seedance2_text_inputs, default_ratio="adaptive"),
                    display_name="模型",
                    tooltip="Seedance 2.0 for maximum quality; Seedance 2.0 Fast for speed optimization.",
                ),
                IO.Image.Input("first_frame", display_name="首帧图", tooltip="视频首帧图片。", optional=True),
                IO.Image.Input("last_frame", display_name="尾帧图", tooltip="视频尾帧图片。", optional=True),
                IO.String.Input(
                    "first_frame_asset_id",
                    display_name="首帧资源 ID",
                    default="",
                    tooltip="Provider asset_id to use as the first frame. Mutually exclusive with first_frame image if enforced by provider.",
                    optional=True,
                ),
                IO.String.Input(
                    "last_frame_asset_id",
                    display_name="尾帧资源 ID",
                    default="",
                    tooltip="Provider asset_id to use as the last frame. Mutually exclusive with last_frame image if enforced by provider.",
                    optional=True,
                ),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=0,
                    min=0,
                    max=2147483647,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    control_after_generate=True,
                    tooltip="Seed controls whether the node should re-run; results may be non-deterministic depending on provider.",
                ),
                IO.Boolean.Input(
                    "watermark",
                    display_name="水印",
                    default=False,
                    tooltip="Whether to add a watermark to the video, if supported by the configured API.",
                    advanced=True,
                ),
            ],
            outputs=[IO.Video.Output(display_name="视频"), IO.String.Output(display_name="视频路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(
        cls,
        model: dict,
        seed: int = 0,
        watermark: bool = False,
        first_frame: Any = None,
        last_frame: Any = None,
        first_frame_asset_id: str = "",
        last_frame_asset_id: str = "",
    ):
        return generate_video(
            _load_provider_config("seedance2"),
            operation="seedance2_first_last_frame",
            model=model.get("model", "Seedance 2.0"),
            prompt=model.get("prompt", ""),
            resolution=model.get("resolution", "720p"),
            ratio=model.get("ratio", "adaptive"),
            duration=model.get("duration", 7),
            seed=seed,
            first_frame=first_frame,
            last_frame=last_frame,
            extra_values={
                "generate_audio": model.get("generate_audio", True),
                "watermark": watermark,
                "first_frame_asset_id": first_frame_asset_id,
                "last_frame_asset_id": last_frame_asset_id,
            },
        )


class CompanySeedance2ReferenceVideo(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="CompanySeedance2ReferenceVideo",
            display_name="公司 Seedance 2.0 参考生成视频",
            category="company-remote/video/Seedance",
            description="公司远程订阅 Seedance 2.0 参考图 / 参考视频生成节点。",
            search_aliases=["Company Seedance 2.0 Reference to Video", "Seedance Reference Video"],
            inputs=[
                IO.DynamicCombo.Input(
                    "model",
                    options=_dynamic_seedance_options(_seedance2_reference_inputs, default_ratio="adaptive"),
                    display_name="模型",
                    tooltip="Seedance 2.0 for maximum quality; Seedance 2.0 Fast for speed optimization.",
                ),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=0,
                    min=0,
                    max=2147483647,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    control_after_generate=True,
                    tooltip="Seed controls whether the node should re-run; results may be non-deterministic depending on provider.",
                ),
                IO.Boolean.Input(
                    "watermark",
                    display_name="水印",
                    default=False,
                    tooltip="Whether to add a watermark to the video, if supported by the configured API.",
                    advanced=True,
                ),
            ],
            outputs=[IO.Video.Output(display_name="视频"), IO.String.Output(display_name="视频路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(cls, model: dict, seed: int = 0, watermark: bool = False):
        reference_images = _dict_values(model.get("reference_images", {}))
        reference_videos = _dict_values(model.get("reference_videos", {}))
        reference_assets = _dict_values(model.get("reference_assets", {}))
        return generate_video(
            _load_provider_config("seedance2"),
            operation="seedance2_reference_video",
            model=model.get("model", "Seedance 2.0"),
            prompt=model.get("prompt", ""),
            resolution=model.get("resolution", "720p"),
            ratio=model.get("ratio", "adaptive"),
            duration=model.get("duration", 7),
            seed=seed,
            reference_images=reference_images,
            reference_video=reference_videos[0] if reference_videos else None,
            reference_videos=reference_videos,
            extra_values={
                "generate_audio": model.get("generate_audio", True),
                "watermark": watermark,
                "auto_downscale": model.get("auto_downscale", True),
                "auto_upscale": model.get("auto_upscale", False),
                "reference_assets": reference_assets,
            },
        )


class CompanyKlingImageToVideo(IO.ComfyNode):
    @classmethod
    def define_schema(cls) -> IO.Schema:
        return IO.Schema(
            node_id="CompanyKlingImageToVideo",
            display_name="公司 Kling 图生视频",
            category="company-remote/video/Kling",
            description="公司远程订阅 Kling 图生视频节点。",
            search_aliases=["Company Kling Image to Video", "Kling Image(First Frame) to Video"],
            inputs=[
                IO.Image.Input("start_frame", display_name="首帧图", tooltip="用于生成视频的参考图片。"),
                IO.String.Input("prompt", display_name="提示词", multiline=True, tooltip="正向提示词。"),
                IO.String.Input("negative_prompt", display_name="负面提示词", multiline=True, tooltip="负向提示词。"),
                IO.Combo.Input("model_name", options=KLING_MODEL_OPTIONS, default="kling-v2-master", display_name="模型"),
                IO.Float.Input("cfg_scale", display_name="提示词相关度", default=0.8, min=0.0, max=1.0),
                IO.Combo.Input("mode", options=KLING_MODE_OPTIONS, default="std", display_name="模式"),
                IO.Combo.Input("aspect_ratio", options=KLING_ASPECT_RATIO_OPTIONS, default="16:9", display_name="比例"),
                IO.Combo.Input("duration", options=KLING_DURATION_OPTIONS, default="5", display_name="时长"),
            ],
            outputs=[
                IO.Video.Output(display_name="视频"),
                IO.String.Output(display_name="视频路径"),
                IO.String.Output(display_name="视频 ID"),
                IO.String.Output(display_name="时长"),
            ],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(
        cls,
        start_frame: Any,
        prompt: str,
        negative_prompt: str,
        model_name: str,
        cfg_scale: float,
        mode: str,
        aspect_ratio: str,
        duration: str,
    ):
        video, path = generate_video(
            _load_provider_config("kling"),
            operation="kling_image_to_video",
            model=model_name,
            prompt=prompt,
            negative_prompt=negative_prompt,
            duration=float(duration),
            ratio=aspect_ratio,
            image=start_frame,
            extra_values={"model_name": model_name, "cfg_scale": cfg_scale, "mode": mode},
        )
        return video, path, "", str(duration)


class CompanyViduImageToVideo(IO.ComfyNode):
    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="CompanyViduImageToVideo",
            display_name="公司 Vidu Q3 图生视频",
            category="company-remote/video/Vidu",
            description="公司远程订阅 Vidu Q3 图生视频节点。",
            search_aliases=["Company Vidu Q3 Image-to-Video Generation", "Vidu Image to Video"],
            inputs=[
                IO.DynamicCombo.Input(
                    "model",
                    display_name="模型",
                    options=[
                        IO.DynamicCombo.Option(
                            "viduq3-pro",
                            [
                                IO.Combo.Input("resolution", options=["720p", "1080p", "2K"], display_name="分辨率", tooltip="输出视频分辨率。"),
                                IO.Int.Input(
                                    "duration",
                                    display_name="时长",
                                    default=5,
                                    min=1,
                                    max=16,
                                    step=1,
                                    display_mode=IO.NumberDisplay.slider,
                                    tooltip="Duration of the output video in seconds.",
                                ),
                                IO.Boolean.Input(
                                    "audio",
                                    display_name="生成音频",
                                    default=False,
                                    tooltip="When enabled, outputs video with sound (including dialogue and sound effects).",
                                ),
                            ],
                        ),
                        IO.DynamicCombo.Option(
                            "viduq3-turbo",
                            [
                                IO.Combo.Input("resolution", options=["720p", "1080p"], display_name="分辨率", tooltip="输出视频分辨率。"),
                                IO.Int.Input(
                                    "duration",
                                    display_name="时长",
                                    default=5,
                                    min=1,
                                    max=16,
                                    step=1,
                                    display_mode=IO.NumberDisplay.slider,
                                    tooltip="Duration of the output video in seconds.",
                                ),
                                IO.Boolean.Input(
                                    "audio",
                                    display_name="生成音频",
                                    default=False,
                                    tooltip="When enabled, outputs video with sound (including dialogue and sound effects).",
                                ),
                            ],
                        ),
                    ],
                    tooltip="Model to use for video generation.",
                ),
                IO.Image.Input("image", display_name="图片", tooltip="作为生成视频首帧的图片。"),
                IO.String.Input("prompt", display_name="提示词", multiline=True, default="", tooltip="可选的视频生成提示词。"),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=1,
                    min=0,
                    max=2147483647,
                    step=1,
                    display_mode=IO.NumberDisplay.number,
                    control_after_generate=True,
                ),
            ],
            outputs=[IO.Video.Output(display_name="视频"), IO.String.Output(display_name="视频路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(cls, model: dict, image: Any, prompt: str, seed: int = 1):
        return generate_video(
            _load_provider_config("vidu"),
            operation="vidu_image_to_video",
            model=model.get("model", "viduq3-pro"),
            prompt=prompt,
            resolution=model.get("resolution", "720p"),
            duration=model.get("duration", 5),
            seed=seed,
            image=image,
            extra_values={"audio": model.get("audio", False)},
        )


class CompanyMiniMaxHailuoVideo(IO.ComfyNode):
    @classmethod
    def define_schema(cls) -> IO.Schema:
        return IO.Schema(
            node_id="CompanyMiniMaxHailuoVideo",
            display_name="公司 MiniMax / Hailuo 视频",
            category="company-remote/video/MiniMax",
            description="公司远程订阅 MiniMax / Hailuo 视频生成节点。",
            search_aliases=["Company MiniMax Hailuo Video", "MiniMax Hailuo Video"],
            inputs=[
                IO.String.Input(
                    "prompt_text",
                    display_name="提示词",
                    multiline=True,
                    default="",
                    tooltip="Text prompt to guide the video generation.",
                ),
                IO.Int.Input(
                    "seed",
                    display_name="种子",
                    default=0,
                    min=0,
                    max=0xFFFFFFFFFFFFFFFF,
                    step=1,
                    control_after_generate=True,
                    tooltip="The random seed used for creating the noise.",
                    optional=True,
                ),
                IO.Image.Input(
                    "first_frame_image",
                    display_name="首帧图",
                    tooltip="可选，用作视频首帧的图片。",
                    optional=True,
                ),
                IO.Boolean.Input(
                    "prompt_optimizer",
                    display_name="优化提示词",
                    default=True,
                    tooltip="Optimize prompt to improve generation quality when needed.",
                    optional=True,
                ),
                IO.Combo.Input(
                    "duration",
                    options=[6, 10],
                    display_name="时长",
                    default=6,
                    tooltip="The length of the output video in seconds.",
                    optional=True,
                ),
                IO.Combo.Input(
                    "resolution",
                    options=["768P", "1080P"],
                    display_name="分辨率",
                    default="768P",
                    tooltip="The dimensions of the video display. 1080p is 1920x1080, 768p is 1366x768.",
                    optional=True,
                ),
            ],
            outputs=[IO.Video.Output(display_name="视频"), IO.String.Output(display_name="视频路径")],
            is_api_node=True,
            is_output_node=True,
        )

    @classmethod
    def execute(
        cls,
        prompt_text: str,
        seed: int = 0,
        first_frame_image: Any = None,
        prompt_optimizer: bool = True,
        duration: int = 6,
        resolution: str = "768P",
    ):
        return generate_video(
            _load_provider_config("minimax_hailuo"),
            operation="minimax_hailuo_video",
            model="MiniMax-Hailuo-02",
            prompt=prompt_text,
            duration=float(duration),
            resolution=resolution,
            seed=seed,
            image=first_frame_image,
            extra_values={"prompt_optimizer": prompt_optimizer},
        )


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
    "CompanySeedreamImage": "公司 Seedream 图片生成 / 编辑",
    "CompanySeedance2TextToVideo": "公司 Seedance 2.0 文生视频",
    "CompanySeedance2FirstLastFrame": "公司 Seedance 2.0 首尾帧视频",
    "CompanySeedance2ReferenceVideo": "公司 Seedance 2.0 参考生成视频",
    "CompanyKlingImageToVideo": "公司 Kling 图生视频",
    "CompanyViduImageToVideo": "公司 Vidu Q3 图生视频",
    "CompanyMiniMaxHailuoVideo": "公司 MiniMax / Hailuo 视频",
}
