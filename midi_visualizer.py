"""
MIDI分轨可视化模块
提供ASCII和图形化可视化功能
"""

import numpy as np
import pretty_midi
from typing import List, Dict, Tuple
from midi_core import NoteFeature, MIDITrackSeparator


def generate_piano_roll_ascii(
    midi_data: pretty_midi.PrettyMIDI,
    width: int = 80,
    height: int = 16
) -> str:
    """生成ASCII钢琴卷帘图"""
    separator = MIDITrackSeparator()
    features = separator.extract_features(midi_data)
    
    if not features:
        return "No notes found"
    
    min_time = min(f.start for f in features)
    max_time = max(f.end for f in features)
    time_range = max_time - min_time if max_time > min_time else 1
    
    min_pitch = min(f.pitch for f in features)
    max_pitch = max(f.pitch for f in features)
    pitch_range = max_pitch - min_pitch if max_pitch > min_pitch else 1
    
    grid = [[' ' for _ in range(width)] for _ in range(height)]
    
    for feat in features:
        x_start = int((feat.start - min_time) / time_range * (width - 1))
        x_end = int((feat.end - min_time) / time_range * (width - 1))
        y = int((feat.pitch - min_pitch) / pitch_range * (height - 1))
        y = height - 1 - y
        
        for x in range(max(0, x_start), min(width, x_end + 1)):
            if 0 <= y < height:
                velocity_char = '█' if feat.velocity > 80 else '▓' if feat.velocity > 50 else '░'
                grid[y][x] = velocity_char
    
    lines = []
    lines.append(f"Pitch: {min_pitch}-{max_pitch} | Time: {time_range:.1f}s")
    lines.append("┌" + "─" * width + "┐")
    
    for row in grid:
        lines.append("│" + "".join(row) + "│")
    
    lines.append("└" + "─" * width + "┘")
    
    return "\n".join(lines)


def generate_density_curve(
    midi_data: pretty_midi.PrettyMIDI,
    width: int = 60,
    height: int = 8
) -> str:
    """生成密度曲线ASCII图"""
    separator = MIDITrackSeparator()
    features = separator.extract_features(midi_data)
    
    if not features:
        return "No notes found"
    
    duration = max(f.end for f in features)
    window = 1.0
    
    time_points = np.linspace(0, duration, width)
    densities = []
    
    for t in time_points:
        count = sum(1 for f in features if f.start <= t < f.end)
        densities.append(count)
    
    max_density = max(densities) if densities else 1
    
    lines = []
    lines.append(f"Density (max={max_density} notes/sec)")
    lines.append("┌" + "─" * width + "┐")
    
    for h in range(height, 0, -1):
        row = ["│"]
        threshold = (h - 1) / height * max_density
        
        for d in densities:
            if d >= threshold:
                row.append("█")
            elif d >= threshold - max_density / height:
                row.append("▓")
            else:
                row.append(" ")
        
        row.append("│")
        lines.append("".join(row))
    
    lines.append("└" + "─" * width + "┘")
    lines.append(f"0s{' ' * (width-10)}{duration:.1f}s")
    
    return "\n".join(lines)


def generate_pitch_histogram(
    midi_data: pretty_midi.PrettyMIDI,
    width: int = 40
) -> str:
    """生成音高直方图ASCII"""
    separator = MIDITrackSeparator()
    features = separator.extract_features(midi_data)
    
    if not features:
        return "No notes found"
    
    pitch_counts = {}
    for feat in features:
        pitch_counts[feat.pitch] = pitch_counts.get(feat.pitch, 0) + 1
    
    min_pitch = min(pitch_counts.keys())
    max_pitch = max(pitch_counts.keys())
    
    buckets = min(width, max_pitch - min_pitch + 1)
    bucket_size = max(1, (max_pitch - min_pitch + 1) // buckets)
    histogram = {}
    
    for pitch, count in pitch_counts.items():
        bucket = (pitch - min_pitch) // bucket_size
        histogram[bucket] = histogram.get(bucket, 0) + count
    
    max_count = max(histogram.values())
    
    lines = []
    lines.append(f"Pitch Distribution ({min_pitch}-{max_pitch})")
    
    for bucket in range(buckets):
        if bucket not in histogram:
            continue
        
        count = histogram[bucket]
        bar_length = int(count / max_count * 25) if max_count > 0 else 0
        
        pitch_low = min_pitch + bucket * bucket_size
        pitch_high = min(pitch_low + bucket_size - 1, max_pitch)
        
        bar = "█" * bar_length
        lines.append(f"{pitch_low:3d}-{pitch_high:3d} |{bar:<25} {count:4d}")
    
    return "\n".join(lines)


def generate_velocity_chart(
    midi_data: pretty_midi.PrettyMIDI,
    width: int = 40
) -> str:
    """生成力度分布图ASCII"""
    separator = MIDITrackSeparator()
    features = separator.extract_features(midi_data)
    
    if not features:
        return "No notes found"
    
    ranges = [(0, 32), (32, 64), (64, 96), (96, 128)]
    range_names = ['PPP-PP (0-31)', 'P-MP (32-63)', 'MF-F (64-95)', 'FF-FFF (96-127)']
    counts = [0, 0, 0, 0]
    
    for feat in features:
        for i, (low, high) in enumerate(ranges):
            if low <= feat.velocity < high:
                counts[i] += 1
                break
    
    total = sum(counts)
    max_count = max(counts)
    
    lines = []
    lines.append(f"Velocity Distribution (Total: {total} notes)")
    
    for name, count in zip(range_names, counts):
        percentage = count / total * 100 if total > 0 else 0
        bar_length = int(count / max_count * width) if max_count > 0 else 0
        bar = "█" * bar_length
        lines.append(f"{name:15s} |{bar:<{width}} {count:4d} ({percentage:5.1f}%)")
    
    return "\n".join(lines)


def analyze_separated_tracks(
    separated: Dict[str, pretty_midi.PrettyMIDI]
) -> List[Dict]:
    """分析分轨结果，返回统计信息列表"""
    results = []
    separator = MIDITrackSeparator()
    
    for name, midi_data in sorted(separated.items()):
        features = separator.extract_features(midi_data)
        
        if not features:
            continue
        
        pitches = [f.pitch for f in features]
        velocities = [f.velocity for f in features]
        
        results.append({
            'name': name,
            'note_count': len(features),
            'pitch_min': min(pitches),
            'pitch_max': max(pitches),
            'pitch_mean': float(np.mean(pitches)),
            'velocity_mean': float(np.mean(velocities)),
            'duration': max(f.end for f in features) - min(f.start for f in features)
        })
    
    return results
