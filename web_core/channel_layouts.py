"""
多声道默认布局模块。
Default multichannel layout module.

这里只负责描述“哪个输出声道由哪些 stem、以什么相对音量组成”，
不执行音频混合；混合逻辑位于 ``web_core.audio_mixing``。
This module only describes which stems and relative gains form each output
channel; rendering logic lives in ``web_core.audio_mixing``.
"""

# 输出声道的标准写入顺序。项目中的 5/7 表示全带宽声道数，LFE 额外计算。
# Standard output-channel write order. In this project 5/7 counts full-bandwidth channels; LFE is additional.
CHANNEL_ORDER_51 = [
    "left_front",
    "right_front",
    "center",
    "lfe",
    "left_surround",
    "right_surround",
]

# FLAC/WAV 8 声道标准是 L、R、C、LFE、LB、RB、LS、RS；后环绕必须先于侧环绕写入。
# The FLAC/WAV eight-channel standard is L, R, C, LFE, LB, RB, LS, RS;
# rear surrounds must be written before side surrounds.
CHANNEL_ORDER_71 = [
    "left_front",
    "right_front",
    "center",
    "lfe",
    "rear_left_surround",
    "rear_right_surround",
    "left_surround",
    "right_surround",
]

# 影视 LFE 声道的常用上限；Dolby 5.1 编码链路通常按 120 Hz 处理。
# Common upper limit for cinematic LFE; Dolby 5.1 encoding chains normally treat it as 120 Hz.
CINEMATIC_LFE_LOWPASS_HZ = 120

# 分贝到线性增益的常用近似值，便于在配置中阅读和微调。
# Common dB-to-linear-gain approximations, kept readable for manual fine-tuning.
GAIN_MINUS_1_DB = 0.89
GAIN_MINUS_2_DB = 0.79
GAIN_MINUS_3_DB = 0.71
GAIN_MINUS_6_DB = 0.5
GAIN_MINUS_8_DB = 0.4
GAIN_MINUS_9_DB = 0.35
GAIN_MINUS_10_DB = 0.32
GAIN_MINUS_12_DB = 0.25
GAIN_MINUS_15_DB = 0.18
GAIN_MINUS_18_DB = 0.13


def _source(source, channel, volume=1.0, lowpass_hz=None, decorrelate=None):
    """
    构造单个 stem 路由配置。
    Build a single stem-routing configuration.

    Params：
    - source: str，stem 名称。
      str, stem name.
    - channel: str，取 stem 的 ``left``、``right`` 或 ``mono`` 成分。
      str, use the stem's ``left``, ``right``, or ``mono`` component.
    - volume: float，线性音量增益。
      float, linear volume gain.
    - lowpass_hz: int | float | None，可选低通截止频率。
      int | float | None, optional low-pass cutoff frequency.
    - decorrelate: int | None，可选去相关种子；设置后该路由在混入前经幅度平坦、
      相位随机的 FIR 卷积去相关。
      int | None, optional decorrelation seed; when set, the route is convolved with
      a flat-magnitude random-phase FIR before mixing in.

    Returns:
    - dict：混音器可执行的路由配置。
      dict, routing configuration executable by the mixer.
    """
    config = {"source": source, "channel": channel, "volume": volume}
    if lowpass_hz is not None:
        config["lowpass_hz"] = lowpass_hz
    if decorrelate is not None:
        config["decorrelate"] = decorrelate
    return config


def get_music_channel_config_51():
    """
    获取音乐六轨模型的 5.1 默认配置。
    Get the default 5.1 configuration for the six-stem music layout.

    遵循沉浸式音乐混音与参考级上混器（Dolby Pro Logic II 音乐模式 Center Width）
    的实践：前方立体声对完整保留原始伴奏声像；主唱以中置为锚——这是中置声道存在
    的意义，可在所有听音位保持稳定的中央定位；同时人声以低电平（-9 dB）**去相关
    宽度分量**进入左右前，为纯粹中置的人声恢复自然的宽度感。宽度分量以幅度平坦、
    相位随机的 FIR 派生且左右使用不同种子，与中置锚定及彼此之间均不相干——这
    不是干声复制，不会产生梳状滤波。低音在前方全频保留（低音乐器的泛音结构远超
    LFE 的 120 Hz 上限），LFE 仅接收经 120 Hz 低通派生的低音分量，与影院低音
    管理逻辑一致。环绕只承载伴奏氛围且不包含人声，由混音引擎统一做去相关处理
    （非干声复制）。
    Following immersive-music mixing practice and reference upmixers (the Center
    Width mechanism of Dolby Pro Logic II's Music mode): the frontal stereo pair
    preserves the original accompaniment imaging in full; lead vocals anchor to
    center—the very reason the center channel exists, giving stable central
    localization at every seat—while a low-level (-12 dB) **decorrelated width
    component** of the vocal enters the front left/right pair, restoring natural
    width to an otherwise pinpoint central vocal. The width components derive
    from flat-magnitude random-phase FIRs with different seeds per side, staying
    incoherent with the center anchor and with each other — this is not dry
    duplication and produces no comb filtering. Bass stays full-range in the
    fronts (a bass instrument's harmonics extend far beyond the 120 Hz LFE
    ceiling), while LFE receives only the low-passed bass component consistent
    with theatrical bass management. Surrounds carry accompaniment ambience
    without any vocals and are decorrelated by the mixing engine rather than
    dry-copied.

    Returns:
    - dict：5.1 声道默认路由。
      dict, default 5.1 channel routing.
    """
    return {
        "left_front": {
            "name": "左前 (L)",
            "sources": [
                _source("bass", "left"),
                _source("drums", "left"),
                _source("guitar", "left"),
                _source("piano", "left"),
                _source("other", "left"),
                # 人声宽度分量：去相关种子 5501，与中置锚定及右侧分量均不相干。
                # Vocal width component: decorrelation seed 5501, incoherent with
                # both the center anchor and the right-side component.
                _source("vocals", "mono", volume=GAIN_MINUS_9_DB, decorrelate=5501),
            ],
        },
        "right_front": {
            "name": "右前 (R)",
            "sources": [
                _source("bass", "right"),
                _source("drums", "right"),
                _source("guitar", "right"),
                _source("piano", "right"),
                _source("other", "right"),
                # 人声宽度分量：去相关种子 6602，与左侧分量不相干。
                # Vocal width component: decorrelation seed 6602, incoherent with
                # the left-side component.
                _source("vocals", "mono", volume=GAIN_MINUS_9_DB, decorrelate=6602),
            ],
        },
        "center": {
            "name": "中置 (C)",
            "sources": [_source("vocals", "mono")],
        },
        "lfe": {
            "name": "低音 (LFE)",
            "sources": [
                _source(
                    "bass",
                    "mono",
                    volume=GAIN_MINUS_10_DB,
                    lowpass_hz=CINEMATIC_LFE_LOWPASS_HZ,
                )
            ],
        },
        "left_surround": {
            "name": "左环绕 (LS)",
            "sources": [
                _source("drums", "left", volume=GAIN_MINUS_12_DB),
                _source("guitar", "left", volume=GAIN_MINUS_9_DB),
                _source("piano", "left", volume=GAIN_MINUS_9_DB),
                _source("other", "left", volume=GAIN_MINUS_9_DB),
            ],
        },
        "right_surround": {
            "name": "右环绕 (RS)",
            "sources": [
                _source("drums", "right", volume=GAIN_MINUS_12_DB),
                _source("guitar", "right", volume=GAIN_MINUS_9_DB),
                _source("piano", "right", volume=GAIN_MINUS_9_DB),
                _source("other", "right", volume=GAIN_MINUS_9_DB),
            ],
        },
    }


def get_music_channel_config_71():
    """
    获取音乐六轨模型的 7.1 默认配置。
    Get the default 7.1 configuration for the six-stem music layout.

    7.1 沿用 5.1 的前方声场，并让侧环绕承担主要伴奏氛围；后环绕进一步降低
    电平，避免折叠到 5.1 时环绕能量堆积。
    The 7.1 layout reuses the 5.1 frontal sound stage, makes side surrounds carry
    the main accompaniment ambience, and lowers rear surrounds further to prevent
    surround-energy buildup when folded down to 5.1.

    Returns:
    - dict：7.1 声道默认路由。
      dict, default 7.1 channel routing.
    """
    config = get_music_channel_config_51()

    # 侧环绕承担主要氛围，后环绕再低约 3 dB；侧后与后环绕在引擎中使用不同的
    # 去相关种子与更长的微延迟，彼此之间同样互不相关，折叠到 5.1 时不会能量堆积。
    # Side surrounds carry the main ambience while rear surrounds sit about 3 dB
    # lower; side and rear surrounds use distinct decorrelation seeds and longer
    # micro-delays in the engine so they are mutually decorrelated as well and do
    # not build up energy when folded down to 5.1.
    config["rear_left_surround"] = {
        "name": "左后环绕 (LB)",
        "sources": [
            _source("drums", "left", volume=GAIN_MINUS_15_DB),
            _source("guitar", "left", volume=GAIN_MINUS_12_DB),
            _source("piano", "left", volume=GAIN_MINUS_12_DB),
            _source("other", "left", volume=GAIN_MINUS_12_DB),
        ],
    }
    config["rear_right_surround"] = {
        "name": "右后环绕 (RB)",
        "sources": [
            _source("drums", "right", volume=GAIN_MINUS_15_DB),
            _source("guitar", "right", volume=GAIN_MINUS_12_DB),
            _source("piano", "right", volume=GAIN_MINUS_12_DB),
            _source("other", "right", volume=GAIN_MINUS_12_DB),
        ],
    }
    return config


def get_cinematic_channel_config_51():
    """
    获取影视剧三分离模型的 5.1 默认配置。
    Get the default 5.1 configuration for the cinematic speech/music/sfx layout.

    遵循电影混音行业标准：对白 100% 只进中置——SMPTE/Dolby 影院实践中对白绝不复制
    到左右前，以保证所有座位对白锚定银幕中央且清晰度不受梳状滤波影响；配乐与音效
    在左右前保持立体声银幕定位；环绕中的配乐/音效由引擎统一去相关派生（非干声复制），
    与影院混音中配乐包围感的实现方式一致；LFE 只接收经 120 Hz 低通派生的音效分量。
    Following film-mixing industry standards: dialogue goes 100% to center only—
    SMPTE/Dolby theatrical practice never copies dialogue into the left/right fronts,
    keeping dialogue anchored to the screen center at every seat with no comb-filter
    damage to intelligibility; score and effects keep stereo screen positioning in
    the fronts; surround score/effects are decorrelated derivations rendered by the
    engine (never dry copies), matching how theatrical mixes achieve envelopment;
    LFE receives only the low-passed effects component at 120 Hz.

    Returns:
    - dict：影视剧 5.1 声道默认路由。
      dict, default cinematic 5.1 channel routing.
    """
    return {
        "left_front": {
            "name": "左前 (L)",
            "sources": [
                _source("music", "left"),
                _source("sfx", "left"),
            ],
        },
        "right_front": {
            "name": "右前 (R)",
            "sources": [
                _source("music", "right"),
                _source("sfx", "right"),
            ],
        },
        "center": {
            "name": "中置 (C)",
            "sources": [_source("speech", "mono")],
        },
        "lfe": {
            "name": "低音 (LFE)",
            "sources": [
                _source(
                    "sfx",
                    "mono",
                    volume=GAIN_MINUS_10_DB,
                    lowpass_hz=CINEMATIC_LFE_LOWPASS_HZ,
                )
            ],
        },
        "left_surround": {
            "name": "左环绕 (LS)",
            "sources": [
                _source("music", "left", volume=GAIN_MINUS_9_DB),
                _source("sfx", "left", volume=GAIN_MINUS_12_DB),
            ],
        },
        "right_surround": {
            "name": "右环绕 (RS)",
            "sources": [
                _source("music", "right", volume=GAIN_MINUS_9_DB),
                _source("sfx", "right", volume=GAIN_MINUS_12_DB),
            ],
        },
    }


def get_cinematic_channel_config_71():
    """
    获取影视剧三分离模型的 7.1 默认配置。
    Get the default 7.1 configuration for the cinematic speech/music/sfx layout.

    7.1 中侧环绕承担主要包围感，后环绕再低约 3 dB，避免折叠到 5.1 时环绕能量堆积。
    In 7.1, side surrounds carry the main envelopment while rear surrounds are about
    3 dB lower, reducing surround-energy buildup when folded down to 5.1.

    Returns:
    - dict：影视剧 7.1 声道默认路由。
      dict, default cinematic 7.1 channel routing.
    """
    config = get_cinematic_channel_config_51()

    # 后方声道追加在 5.1 配置之上，前方 L/R/C/LFE 与 5.1 完全一致。
    # Rear channels are appended to the 5.1 config; frontal L/R/C/LFE remain exactly the same.
    config["rear_left_surround"] = {
        "name": "左后环绕 (LB)",
        "sources": [
            _source("music", "left", volume=GAIN_MINUS_12_DB),
            _source("sfx", "left", volume=GAIN_MINUS_15_DB),
        ],
    }
    config["rear_right_surround"] = {
        "name": "右后环绕 (RB)",
        "sources": [
            _source("music", "right", volume=GAIN_MINUS_12_DB),
            _source("sfx", "right", volume=GAIN_MINUS_15_DB),
        ],
    }
    return config


def get_default_channel_config(channel_count, source_layout="music"):
    """
    按输出声道数和音源布局获取默认配置。
    Get the default configuration for an output channel count and source layout.

    Params：
    - channel_count: int，全带宽声道数，支持 5 或 7。
      int, full-bandwidth channel count; 5 or 7 are supported.
    - source_layout: str，音源布局标识。
      str, source-layout identifier.

    Returns:
    - dict：对应模型布局和声道数的默认配置。
      dict, default configuration for the model layout and channel count.

    Raises:
    - ValueError：声道数或布局不受支持时抛出。
      ValueError, raised when the channel count or layout is unsupported.
    """
    builders = {
        "music": {
            5: get_music_channel_config_51,
            7: get_music_channel_config_71,
        },
        "cinematic": {
            5: get_cinematic_channel_config_51,
            7: get_cinematic_channel_config_71,
        },
    }

    if source_layout not in builders:
        supported = ", ".join(sorted(builders))
        raise ValueError(f"未知音源布局 / Unknown source layout: {source_layout}; supported: {supported}")
    if channel_count not in builders[source_layout]:
        raise ValueError(f"无效声道数量 / Invalid channel count: {channel_count}")

    return builders[source_layout][channel_count]()


def get_channel_order(channel_count):
    """
    获取输出 FLAC/WAV 的声道写入顺序。
    Get the channel write order for output FLAC/WAV files.

    Params：
    - channel_count: int，全带宽声道数，支持 5 或 7。
      int, full-bandwidth channel count; 5 or 7 are supported.

    Returns:
    - list[str]：声道键列表。
      list[str], channel-key list.
    """
    if channel_count == 5:
        return list(CHANNEL_ORDER_51)
    if channel_count == 7:
        return list(CHANNEL_ORDER_71)
    raise ValueError(f"无效声道数量 / Invalid channel count: {channel_count}")
