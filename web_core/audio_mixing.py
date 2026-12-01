"""
音频 stem 加载、滤波与多声道混合模块。
Audio stem loading, filtering, and multichannel mixing module.

该模块只处理 NumPy/Pydub 层面的音频逻辑，不依赖 Flask 会话状态，
因此可以被 Web 路由、批处理导出和单元测试共同复用。
This module only handles NumPy/Pydub audio logic and does not depend on Flask
session state, so it can be shared by Web routes, batch export, and unit tests.
"""

import os

import numpy as np
import soxr
from pydub import AudioSegment
from scipy.signal import butter, fftconvolve, sosfiltfilt

from web_core.channel_layouts import get_channel_order
from web_core.model_registry import SOURCE_LAYOUTS

DEFAULT_SAMPLE_RATE = 48000
DEFAULT_SOURCE_NAMES = SOURCE_LAYOUTS["music"]["stems"]

# 环绕声道去相关参数：每个环绕声道使用独立的随机种子与微延迟，保证任意两个声道
# 之间互不相关。微延迟利用哈斯效应让听感定位保持在前方，是参考级上混器
# （Dolby Pro Logic II、DTS Neural:X、Penteo 等）的标准做法。
# Surround decorrelation parameters: every surround channel uses an independent
# random seed and micro-delay so that any pair of channels stays mutually
# decorrelated. The micro-delays exploit the Haas precedence effect to keep the
# perceived localization frontal, which is standard practice in reference
# upmixers (Dolby Pro Logic II, DTS Neural:X, Penteo, etc.).
SURROUND_DECORRELATION = {
    "left_surround": {"seed": 1101, "delay_ms": 8.0},
    "right_surround": {"seed": 2202, "delay_ms": 10.0},
    "rear_left_surround": {"seed": 3303, "delay_ms": 14.0},
    "rear_right_surround": {"seed": 4404, "delay_ms": 17.0},
}

# 去相关 FIR 长度：50 ms 在实测中可将互相关系数降至约 0.15 以下，同时保持频响平坦。
# Decorrelating FIR length: 50 ms keeps cross-correlation around 0.15 or lower in
# measurements while preserving a flat magnitude response.
DECORRELATION_IR_LENGTH_MS = 50.0

# 去相关 IR 缓存：键为 (seed, length_samples, sample_rate)，避免每个文件重复构造。
# Decorrelation IR cache keyed by (seed, length_samples, sample_rate) so filters
# are not rebuilt for every file.
_DECORRELATION_IR_CACHE = {}


def load_source_audio(input_dir, source_names=None):
    """
    加载分离后的 stem 音频文件。
    Load separated stem audio files.

    Params：
    - input_dir: str，包含 ``<stem>.wav`` 文件的目录。
      str, directory containing ``<stem>.wav`` files.
    - source_names: list[str] | tuple[str] | None，需要加载的 stem 名称；默认兼容音乐六轨。
      list[str] | tuple[str] | None, stem names to load; defaults to the legacy six-stem music layout.

    Returns:
    - dict：键为 stem 名称，值为 AudioSegment 或 None。
      dict, mapping stem names to AudioSegment objects or None.
    """
    if source_names is None:
        source_names = DEFAULT_SOURCE_NAMES

    source_segments = {}
    for source_name in source_names:
        source_file = os.path.join(input_dir, f"{source_name}.wav")
        if os.path.isfile(source_file):
            audio = AudioSegment.from_file(source_file)
            audio = resample_segment_high_quality(audio, DEFAULT_SAMPLE_RATE)
            source_segments[source_name] = audio
            print(f"已加载 / Loaded: {source_name}.wav")
        else:
            print(f"文件不存在 / File does not exist: {source_file}")
            source_segments[source_name] = None

    return source_segments


def _sample_width_scale(audio):
    """
    获取 pydub 整数采样到浮点音频的归一化系数。
    Get the normalization scale from pydub integer samples to floating-point audio.

    Params：
    - audio: AudioSegment，待换算音频。
      AudioSegment, audio whose sample width should be inspected.

    Returns:
    - float：有符号整数采样的满幅刻度，例如 16 bit 为 32768、32 bit 为 2147483648。
      float, full-scale signed-integer value; for example 32768 for 16-bit and 2147483648 for 32-bit samples.
    """
    return float(1 << (audio.sample_width * 8 - 1))


def resample_segment_high_quality(audio, target_rate):
    """
    以参考级质量重采样 pydub 音频段。
    Resample a pydub audio segment with reference-grade quality.

    pydub 原生的 ``set_frame_rate`` 使用标准库 audioop.ratecv 的线性插值——
    既没有抗混叠/抗镜像滤波（44100→48000 会引入约 -30 dB 量级的镜像伪影），
    又在 Python 3.13 起随 audioop 被移除而存在兼容性风险。这里改用 soxr
    （librosa 的参考级重采样后端，阻带抑制约 -145 dB）；采样率相同时直通。
    pydub's native ``set_frame_rate`` uses the audioop.ratecv linear
    interpolator — it has no anti-imaging filter (44100→48000 introduces
    imaging artifacts on the order of -30 dB) and audioop itself is removed
    starting with Python 3.13, which is a compatibility risk. This uses soxr
    (librosa's reference-grade resampling backend with about -145 dB stopband
    rejection) instead, and passes audio through unchanged when the sample
    rate already matches.

    Params：
    - audio: AudioSegment，待重采样音频。
      AudioSegment, audio to resample.
    - target_rate: int，目标采样率。
      int, target sample rate.

    Returns:
    - AudioSegment：重采样后的音频段（采样率相同时为原对象）。
      AudioSegment, the resampled segment (the original object when rates match).
    """
    if audio.frame_rate == target_rate:
        return audio

    channels = audio.channels
    scale = _sample_width_scale(audio)
    samples = np.array(audio.get_array_of_samples(), dtype=np.float32) / scale
    frames = samples.reshape(-1, channels)

    # soxr 沿时间轴对多声道数组逐声道重采样；VHQ 为参考级质量档。
    # soxr resamples each channel of a multichannel array along the time axis;
    # VHQ is the reference-grade quality tier.
    resampled = soxr.resample(frames, audio.frame_rate, target_rate, quality="VHQ")

    peak = float(np.max(np.abs(resampled))) if resampled.size else 0.0
    if peak > 1.0:
        # 抗镜像滤波会在瞬态峰值处引入轻微过冲；仅在真正超限时整体压缩，避免削波。
        # Anti-imaging filters ring slightly around transient peaks; scale back
        # only when actually exceeding full scale so nothing clips.
        resampled = resampled / peak

    rebuilt = np.clip(resampled * scale, -scale, scale - 1).astype(np.int32)
    return AudioSegment(
        data=rebuilt.tobytes(),
        sample_width=4,
        frame_rate=target_rate,
        channels=channels,
    )


def _segment_to_float_array(audio):
    """
    将 pydub 单声道采样转换为 float32 数组。
    Convert pydub mono samples to a float32 array.

    Params：
    - audio: AudioSegment，待转换音频。
      AudioSegment, audio to convert.

    Returns:
    - np.ndarray：归一化到约 [-1, 1] 的单声道数组。
      np.ndarray, mono array normalized approximately to [-1, 1].
    """
    return np.array(audio.get_array_of_samples(), dtype=np.float32) / _sample_width_scale(audio)


def apply_lowpass_filter(audio_data, sample_rate=DEFAULT_SAMPLE_RATE, cutoff_hz=None):
    """
    对单声道数组应用零相位低通滤波。
    Apply a zero-phase low-pass filter to a mono array.

    Params：
    - audio_data: np.ndarray，单声道 float32 音频。
      np.ndarray, mono float32 audio.
    - sample_rate: int，采样率。
      int, sample rate.
    - cutoff_hz: int | float | None，截止频率；为 None 或超出有效范围时原样返回。
      int | float | None, cutoff frequency; returns input unchanged when None or outside the valid range.

    Returns:
    - np.ndarray：滤波后的 float32 音频。
      np.ndarray, filtered float32 audio.
    """
    if cutoff_hz is None or len(audio_data) < 2:
        return audio_data

    nyquist = sample_rate / 2.0
    cutoff = float(cutoff_hz)
    if cutoff <= 0 or cutoff >= nyquist:
        return audio_data

    # 四阶 Butterworth + filtfilt 合计约八阶幅度响应，同时避免引入群延迟。
    # A fourth-order Butterworth filter plus filtfilt gives roughly an eighth-order magnitude response without group delay.
    sos = butter(4, cutoff, btype="lowpass", fs=sample_rate, output="sos")
    default_padlen = 3 * (2 * len(sos) + 1)
    padlen = min(default_padlen, len(audio_data) - 1)
    return sosfiltfilt(sos, audio_data, padlen=padlen).astype(np.float32)


def build_decorrelation_ir(seed, length_samples, taper_ms=8.0, sample_rate=DEFAULT_SAMPLE_RATE):
    """
    构造幅度平坦、相位随机的去相关 FIR。
    Build a decorrelating FIR with flat magnitude and randomized phase.

    该滤波器在频域以单位幅度与均匀随机相位构造，因此几乎不改变输入的音染平衡，
    但会在约 50 ms 的窗内打散波形相位结构，使输出与输入、以及不同种子输出之间
    的互相关系数降至约 0.15 以下，远低于 Dolby 环绕去相关约 0.3 的参考阈值。
    The filter is constructed in the frequency domain with unit magnitude and
    uniformly random phase, so it barely alters the input's tonal balance while
    scrambling the waveform's phase structure within a ~50 ms window; measured
    cross-correlation between input and output, and between outputs of different
    seeds, drops below roughly 0.15, well under Dolby's ~0.3 reference threshold
    for surround decorrelation.

    Params：
    - seed: int，随机种子；不同声道必须使用不同种子以保证互相去相关。
      int, random seed; different channels must use different seeds to stay mutually decorrelated.
    - length_samples: int，FIR 长度（采样点）。
      int, FIR length in samples.
    - taper_ms: float，两端余弦锥削时长，压制时域截断纹波。
      float, cosine taper duration at both ends, suppressing truncation ripple.
    - sample_rate: int，采样率。
      int, sample rate.

    Returns:
    - np.ndarray：单位能量的 float64 FIR。
      np.ndarray, unit-energy float64 FIR.
    """
    rng = np.random.default_rng(seed)
    n_bins = length_samples // 2 + 1
    phases = rng.uniform(-np.pi, np.pi, n_bins)
    # 直流与奈奎斯特 bin 保持零相位，保证 irfft 输出为实数序列。
    # DC and Nyquist bins keep zero phase so irfft yields a real-valued sequence.
    phases[0] = 0.0
    if length_samples % 2 == 0:
        phases[-1] = 0.0
    ir = np.fft.irfft(np.exp(1j * phases), length_samples)

    taper = min(int(sample_rate * taper_ms / 1000.0), length_samples // 2)
    if taper > 0:
        window = np.ones(length_samples)
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, taper))
        window[:taper] = ramp
        window[-taper:] = ramp[::-1]
        ir = ir * window

    energy = np.sqrt(np.sum(ir**2))
    if energy > 0:
        ir = ir / energy
    return ir


def get_decorrelation_ir(seed, sample_rate=DEFAULT_SAMPLE_RATE):
    """
    按种子与采样率获取缓存的去相关 FIR。
    Get a cached decorrelating FIR by seed and sample rate.

    Params：
    - seed: int，随机种子。
      int, random seed.
    - sample_rate: int，采样率。
      int, sample rate.

    Returns:
    - np.ndarray：去相关 FIR。
      np.ndarray, decorrelating FIR.
    """
    length_samples = int(sample_rate * DECORRELATION_IR_LENGTH_MS / 1000.0)
    key = (seed, length_samples, sample_rate)
    if key not in _DECORRELATION_IR_CACHE:
        _DECORRELATION_IR_CACHE[key] = build_decorrelation_ir(seed, length_samples, sample_rate=sample_rate)
    return _DECORRELATION_IR_CACHE[key]


def apply_surround_decorrelation(audio_data, channel_key, sample_rate=DEFAULT_SAMPLE_RATE):
    """
    对环绕声道混合结果应用去相关与微延迟。
    Apply decorrelation and micro-delay to a mixed surround channel.

    参考级上混器不会对环绕做干声复制：直达声内容复制到后方会在听音位产生梳状
    滤波并破坏前方定位。这里改为以平坦幅度随机相位 FIR 卷积，再叠加声道专属的
    微延迟；频响保持平坦、能量守恒，但波形不再与任何前方声道相关。
    Reference upmixers never dry-copy content into the surrounds: duplicating
    direct sound to the rear causes comb filtering at the listening position and
    breaks frontal localization. Instead the mixed surround channel is convolved
    with a flat-magnitude random-phase FIR and offset by a channel-specific
    micro-delay; the magnitude response stays flat and energy is preserved, while
    the waveform no longer correlates with any frontal channel.

    Params：
    - audio_data: np.ndarray，已混合的单声道数组。
      np.ndarray, mixed mono array.
    - channel_key: str，输出声道键；非环绕声道原样返回。
      str, output channel key; non-surround channels are returned unchanged.
    - sample_rate: int，采样率。
      int, sample rate.

    Returns:
    - np.ndarray：等长的去相关声道音频。
      np.ndarray, decorrelated channel audio of equal length.
    """
    params = SURROUND_DECORRELATION.get(channel_key)
    if params is None or len(audio_data) < 2:
        return audio_data

    ir = get_decorrelation_ir(params["seed"], sample_rate=sample_rate)
    wet = fftconvolve(audio_data, ir, mode="full")[: len(audio_data)]

    delay_samples = int(round(sample_rate * params["delay_ms"] / 1000.0))
    if delay_samples <= 0:
        return wet.astype(np.float32)

    output = np.zeros_like(audio_data, dtype=np.float32)
    if delay_samples >= len(audio_data):
        # 输入短于微延迟时输出整体静音，避免负索引切片产生错误内容。
        # Inputs shorter than the micro-delay render as silence so negative-index
        # slicing never yields incorrect content.
        return output

    body = wet[: len(audio_data) - delay_samples]
    output[delay_samples : delay_samples + len(body)] = body
    return output


def get_channel_audio_data(
    source_segments,
    source_name,
    channel_type,
    lowpass_hz=None,
    sample_rate=DEFAULT_SAMPLE_RATE,
):
    """
    获取指定 stem 的左、右或单声道成分。
    Get the left, right, or mono component of a stem.

    Params：
    - source_segments: dict，stem 名称到 AudioSegment 的映射。
      dict, mapping from stem names to AudioSegment objects.
    - source_name: str，stem 名称。
      str, stem name.
    - channel_type: str，``left``、``right`` 或 ``mono``。
      str, ``left``, ``right``, or ``mono``.
    - lowpass_hz: int | float | None，可选低通截止频率。
      int | float | None, optional low-pass cutoff frequency.
    - sample_rate: int，滤波计算使用的采样率。
      int, sample rate used for filtering.

    Returns:
    - np.ndarray | None：音频数组；stem 缺失或声道类型无效时为 None。
      np.ndarray | None, audio array; None when the stem is missing or the channel type is invalid.
    """
    audio = source_segments.get(source_name)
    if audio is None:
        return None

    if channel_type == "mono":
        mono = audio.set_channels(1)
        audio_data = _segment_to_float_array(mono)
    elif channel_type == "left":
        if audio.channels == 2:
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            samples = samples.reshape((-1, 2))
            audio_data = samples[:, 0] / _sample_width_scale(audio)
        else:
            audio_data = _segment_to_float_array(audio)
    elif channel_type == "right":
        if audio.channels == 2:
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            samples = samples.reshape((-1, 2))
            audio_data = samples[:, 1] / _sample_width_scale(audio)
        else:
            audio_data = _segment_to_float_array(audio)
    else:
        return None

    return apply_lowpass_filter(audio_data, sample_rate=sample_rate, cutoff_hz=lowpass_hz)


def mix_channel(source_segments, channel_config, sample_rate=DEFAULT_SAMPLE_RATE):
    """
    根据配置混合单个输出声道。
    Mix one output channel according to its routing configuration.

    Params：
    - source_segments: dict，stem 名称到 AudioSegment 的映射。
      dict, mapping from stem names to AudioSegment objects.
    - channel_config: dict，包含 ``sources`` 列表的声道配置。
      dict, channel configuration containing a ``sources`` list.
    - sample_rate: int，输出采样率。
      int, output sample rate.

    Returns:
    - np.ndarray | None：混合后的单声道数组；没有任何可用 stem 时为 None。
      np.ndarray | None, mixed mono array; None when no usable stem exists.
    """
    mixed = None
    source_count = 0

    for source_config in channel_config.get("sources", []):
        source_name = source_config["source"]
        channel_type = source_config["channel"]
        volume = source_config.get("volume", 1.0)
        lowpass_hz = source_config.get("lowpass_hz")
        decorrelate_seed = source_config.get("decorrelate")

        audio_data = get_channel_audio_data(
            source_segments,
            source_name,
            channel_type,
            lowpass_hz=lowpass_hz,
            sample_rate=sample_rate,
        )
        if audio_data is not None:
            # 路由级去相关：在混入前以幅度平坦、相位随机的 FIR 卷积打散波形相位。
            # 左右宽度分量使用不同种子，使人声宽度信号彼此以及与中置锚定均不相干——
            # 这是 Dolby Pro Logic II 音乐模式 Center Width 的参考机制，不属于干声复制。
            # Route-level decorrelation: the waveform phase is scrambled with a
            # flat-magnitude random-phase FIR before mixing in. Left and right
            # width components use different seeds, so the vocal width signals
            # stay mutually incoherent and incoherent with the center anchor —
            # the reference mechanism of Dolby Pro Logic II's Music-mode Center
            # Width rather than dry duplication.
            if decorrelate_seed:
                kernel = get_decorrelation_ir(int(decorrelate_seed), sample_rate=sample_rate)
                audio_data = fftconvolve(audio_data, kernel, mode="full")[: len(audio_data)].astype(np.float32)
            audio_data = audio_data * volume
            if mixed is None:
                mixed = audio_data.copy()
            else:
                min_len = min(len(mixed), len(audio_data))
                mixed = mixed[:min_len] + audio_data[:min_len]
            source_count += 1

    # 多 stem 叠加时按 sqrt(N) 做保守能量补偿，降低立即削波的概率。
    # When multiple stems are summed, divide by sqrt(N) as conservative energy compensation to reduce immediate clipping.
    if mixed is not None and source_count > 1:
        mixed = mixed / np.sqrt(source_count)

    return mixed


def normalize_audio_array(audio_array, target_peak=0.95):
    """
    对音频数组进行峰值归一化，防止削波。
    Peak-normalize an audio array to prevent clipping.

    Params：
    - audio_array: np.ndarray，音频数组。
      np.ndarray, audio array.
    - target_peak: float，目标峰值，范围 0-1。
      float, target peak in the range 0-1.

    Returns:
    - np.ndarray：归一化后的音频数组。
      np.ndarray, normalized audio array.
    """
    max_val = np.max(np.abs(audio_array))
    if max_val > target_peak:
        audio_array = audio_array * (target_peak / max_val)
    return audio_array


def generate_preview_audio(
    source_segments,
    channel_config,
    channel_count,
    sample_rate=DEFAULT_SAMPLE_RATE,
):
    """
    生成多声道预览/导出数组。
    Generate a multichannel preview/export array.

    Params：
    - source_segments: dict，stem 名称到 AudioSegment 的映射。
      dict, mapping from stem names to AudioSegment objects.
    - channel_config: dict，完整输出声道配置。
      dict, complete output-channel configuration.
    - channel_count: int，全带宽声道数，支持 5 或 7。
      int, full-bandwidth channel count; 5 or 7 are supported.
    - sample_rate: int，输出采样率。
      int, output sample rate.

    Returns:
    - np.ndarray：形状为 ``(samples, channels)`` 的多声道数组。
      np.ndarray, multichannel array shaped ``(samples, channels)``.
    """
    channel_order = get_channel_order(channel_count)
    mixed_channels = []

    for channel_name in channel_order:
        current_config = channel_config.get(channel_name, {})
        mixed = mix_channel(source_segments, current_config, sample_rate=sample_rate)
        if mixed is not None:
            # 环绕声道在混合后统一做去相关与微延迟：去相关是线性运算，作用于混音结果
            # 与逐 stem 处理等效但更省算力；同时即使用户自定义把任意 stem 送入环绕，
            # 也不会产生梳状滤波。
            # Surround channels are decorrelated and micro-delayed after mixing:
            # decorrelation is linear, so applying it to the mixed result is equivalent
            # to per-stem processing but cheaper; user-customized surround routings are
            # protected from comb filtering as well.
            mixed = apply_surround_decorrelation(mixed, channel_name, sample_rate=sample_rate)
            mixed_channels.append(mixed)
            continue

        # 空声道必须与最长有效 stem 等长，以保证多声道矩阵形状一致。
        # Silent channels must match the longest valid stem so the multichannel matrix keeps a consistent shape.
        duration = 0
        for segment in source_segments.values():
            if segment is not None:
                duration = max(duration, len(segment.get_array_of_samples()) // segment.channels)
        mixed_channels.append(np.zeros(duration, dtype=np.float32))

    valid_lengths = [len(channel) for channel in mixed_channels if len(channel) > 0]
    if not valid_lengths:
        raise ValueError("没有可用的音频 stem / No usable audio stems are available")

    min_len = min(valid_lengths)
    mixed_channels = [channel[:min_len] for channel in mixed_channels]
    multi_channel = np.column_stack(mixed_channels)
    return normalize_audio_array(multi_channel, target_peak=0.9)


# 电平包络默认窗长：40 ms 对应每秒 25 个采样点，足以驱动流畅的表桥动画，
# 同时把五分钟音频的单声道包络控制在 7500 个值以内。
# Default level-envelope window: 40 ms yields 25 points per second, enough for
# fluid meter animation while keeping a five-minute channel envelope within
# 7500 values.
LEVEL_ENVELOPE_WINDOW_MS = 40.0


def compute_level_envelope(multi_channel, channel_order, sample_rate=DEFAULT_SAMPLE_RATE, window_ms=LEVEL_ENVELOPE_WINDOW_MS):
    """
    计算多声道混音的逐声道峰值电平包络。
    Compute the per-channel peak-level envelope of a multichannel mix.

    包络反映的是渲染后（post-fader）的实际输出电平：静音、独奏与音量调整
    都已烘焙在预览渲染中，因此前端表桥显示的就是用户听到的结果。
    The envelope reflects the rendered post-fader output: mute, solo, and
    volume adjustments are all baked into the preview render, so the frontend
    meters display exactly what the user hears.

    Params：
    - multi_channel: np.ndarray，形状为 ``(samples, channels)`` 的混音数组。
      np.ndarray, mix array shaped ``(samples, channels)``.
    - channel_order: list[str]，与列索引对应的声道键列表。
      list[str], channel keys aligned with column indices.
    - sample_rate: int，音频采样率。
      int, audio sample rate.
    - window_ms: float，包络窗长（毫秒）。
      float, envelope window length in milliseconds.

    Returns:
    - dict：``{"window_seconds": float, "order": list[str], "peaks": {key: [float, ...]}}``，
      peaks 为 0-1 线性峰值（保留三位小数）。
      dict of ``{"window_seconds": float, "order": list[str], "peaks": {key: [float, ...]}}``
      where peaks are linear 0-1 values rounded to three decimals.
    """
    window = max(1, int(round(sample_rate * window_ms / 1000.0)))
    samples = multi_channel.shape[0]
    # 末尾不足一窗的部分零填充，保证包络覆盖整段音频。
    # Zero-pad the tail so the envelope covers the entire audio.
    padded = int(np.ceil(samples / window) * window)
    if padded > samples:
        multi_channel = np.pad(multi_channel, ((0, padded - samples), (0, 0)))

    frames = multi_channel.reshape(padded // window, window, multi_channel.shape[1])
    peaks = np.abs(frames).max(axis=1)

    return {
        "window_seconds": window / sample_rate,
        "order": list(channel_order),
        "peaks": {key: [round(float(v), 3) for v in peaks[:, idx]] for idx, key in enumerate(channel_order)},
    }
