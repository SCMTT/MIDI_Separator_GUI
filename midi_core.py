"""
MIDI分轨核心模块 - MIDI Separator Core
基于音符特征的MIDI分轨算法实现
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
from enum import Enum
from collections import defaultdict
import numpy as np
import pretty_midi


class SeparationStrategy(Enum):
    """分轨策略枚举"""
    BY_PITCH_RANGE = "pitch_range"      # 按音高范围分轨
    BY_VELOCITY = "velocity"            # 按力度分轨
    BY_DENSITY = "density"              # 按音符密度分轨
    BY_CHORD_MELODY = "chord_melody"    # 和弦/旋律分离
    BY_CHANNEL = "channel"              # 按通道分轨
    BY_CLUSTERING = "clustering"        # 基于聚类分轨
    BY_PROGRAM = "program"              # 按乐器程序分轨
    BY_VOICE = "voice"                  # 声部分离
    SMART = "smart"                     # 智能分轨


@dataclass
class NoteFeature:
    """音符特征数据类"""
    pitch: int
    velocity: int
    start: float
    end: float
    duration: float
    channel: int
    program: int
    instrument_name: str = ""
    
    def to_vector(self) -> np.ndarray:
        """转换为特征向量"""
        return np.array([self.pitch, self.velocity, self.duration, self.start])


@dataclass
class SeparationConfig:
    """分轨配置类"""
    strategy: SeparationStrategy = SeparationStrategy.SMART
    
    # 音高分轨配置
    pitch_ranges: List[Tuple[int, int]] = field(default_factory=lambda: [
        (0, 48),    # 低音
        (48, 72),   # 中音
        (72, 128)   # 高音
    ])
    
    # 力度分轨配置
    velocity_threshold: int = 64
    
    # 密度分轨配置
    density_window: float = 2.0
    density_threshold: float = 4.0
    
    # 和弦/旋律分离配置
    chord_time_tolerance: float = 0.05
    melody_min_interval: float = 0.1
    
    # 聚类配置
    n_clusters: int = 4
    feature_weights: Dict[str, float] = field(default_factory=lambda: {
        'pitch': 1.0,
        'velocity': 0.5,
        'duration': 0.5,
        'timing': 0.8
    })
    
    # 声部分离配置
    max_voices: int = 4


class MIDITrackSeparator:
    """MIDI分轨器主类"""
    
    def __init__(self, config: Optional[SeparationConfig] = None):
        self.config = config or SeparationConfig()
        self._setup_strategies()
    
    def _setup_strategies(self):
        """设置分轨策略映射"""
        self.strategies = {
            SeparationStrategy.BY_PITCH_RANGE: self._separate_by_pitch_range,
            SeparationStrategy.BY_VELOCITY: self._separate_by_velocity,
            SeparationStrategy.BY_DENSITY: self._separate_by_density,
            SeparationStrategy.BY_CHORD_MELODY: self._separate_chord_melody,
            SeparationStrategy.BY_CHANNEL: self._separate_by_channel,
            SeparationStrategy.BY_CLUSTERING: self._separate_by_clustering,
            SeparationStrategy.BY_PROGRAM: self._separate_by_program,
            SeparationStrategy.BY_VOICE: self._separate_by_voice,
            SeparationStrategy.SMART: self._smart_separate,
        }
    
    def separate(self, midi_data: pretty_midi.PrettyMIDI) -> Dict[str, pretty_midi.PrettyMIDI]:
        """执行分轨操作"""
        strategy_func = self.strategies.get(self.config.strategy)
        if not strategy_func:
            raise ValueError(f"未知的分轨策略: {self.config.strategy}")
        return strategy_func(midi_data)
    
    def extract_features(self, midi_data: pretty_midi.PrettyMIDI) -> List[NoteFeature]:
        """从MIDI数据中提取音符特征"""
        features = []
        for instrument in midi_data.instruments:
            for note in instrument.notes:
                feature = NoteFeature(
                    pitch=note.pitch,
                    velocity=note.velocity,
                    start=note.start,
                    end=note.end,
                    duration=note.end - note.start,
                    channel=instrument.program if not instrument.is_drum else 9,
                    program=instrument.program,
                    instrument_name=instrument.name
                )
                features.append(feature)
        return sorted(features, key=lambda x: x.start)
    
    def _create_midi_from_features(
        self, 
        features: List[NoteFeature], 
        original_midi: pretty_midi.PrettyMIDI,
        name: str = "Track"
    ) -> pretty_midi.PrettyMIDI:
        """从特征列表创建MIDI对象"""
        new_midi = pretty_midi.PrettyMIDI(resolution=original_midi.resolution)
        
        if not features:
            return new_midi
        
        # 按程序分组
        program_groups = defaultdict(list)
        for feat in features:
            program_groups[feat.program].append(feat)
        
        for program, feats in program_groups.items():
            instrument = pretty_midi.Instrument(program=program)
            for feat in feats:
                note = pretty_midi.Note(
                    velocity=feat.velocity,
                    pitch=feat.pitch,
                    start=feat.start,
                    end=feat.end
                )
                instrument.notes.append(note)
            new_midi.instruments.append(instrument)
        
        # 复制 tempo 和 time signature
        new_midi.time_signature_changes = original_midi.time_signature_changes
        
        return new_midi
    
    def _separate_by_pitch_range(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """按音高范围分轨"""
        features = self.extract_features(midi_data)
        result = {}
        
        range_names = ['Bass', 'Mid', 'High', 'Extra']
        for i, (low, high) in enumerate(self.config.pitch_ranges):
            track_features = [f for f in features if low <= f.pitch < high]
            if track_features:
                name = range_names[min(i, len(range_names)-1)]
                result[f"{name}_{low}-{high}"] = self._create_midi_from_features(
                    track_features, midi_data, name
                )
        
        return result
    
    def _separate_by_velocity(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """按力度分轨"""
        features = self.extract_features(midi_data)
        result = {}
        
        threshold = self.config.velocity_threshold
        
        soft_features = [f for f in features if f.velocity < threshold]
        if soft_features:
            result["Soft"] = self._create_midi_from_features(soft_features, midi_data, "Soft")
        
        loud_features = [f for f in features if f.velocity >= threshold]
        if loud_features:
            result["Loud"] = self._create_midi_from_features(loud_features, midi_data, "Loud")
        
        return result
    
    def _separate_by_density(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """按密度分轨"""
        features = self.extract_features(midi_data)
        if not features:
            return {}
        
        duration = max(f.end for f in features)
        window = self.config.density_window
        threshold = self.config.density_threshold
        
        dense_features = []
        sparse_features = []
        
        for feat in features:
            window_start = max(0, feat.start - window/2)
            window_end = min(duration, feat.start + window/2)
            notes_in_window = sum(1 for f in features if window_start <= f.start < window_end)
            density = notes_in_window / window
            
            if density >= threshold:
                dense_features.append(feat)
            else:
                sparse_features.append(feat)
        
        result = {}
        if dense_features:
            result["Dense"] = self._create_midi_from_features(dense_features, midi_data, "Dense")
        if sparse_features:
            result["Sparse"] = self._create_midi_from_features(sparse_features, midi_data, "Sparse")
        
        return result
    
    def _separate_chord_melody(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """和弦/旋律分离"""
        features = self.extract_features(midi_data)
        if not features:
            return {}
        
        tolerance = self.config.chord_time_tolerance
        time_groups = defaultdict(list)
        
        for feat in features:
            quantized_time = round(feat.start / tolerance) * tolerance
            time_groups[quantized_time].append(feat)
        
        chord_features = []
        melody_features = []
        
        for time, group in time_groups.items():
            if len(group) >= 3:
                chord_features.extend(group)
            elif len(group) == 1:
                melody_features.extend(group)
            else:
                avg_pitch = sum(f.pitch for f in group) / len(group)
                if avg_pitch > 60:
                    melody_features.extend(group)
                else:
                    chord_features.extend(group)
        
        result = {}
        if chord_features:
            result["Chords"] = self._create_midi_from_features(chord_features, midi_data, "Chords")
        if melody_features:
            result["Melody"] = self._create_midi_from_features(melody_features, midi_data, "Melody")
        
        return result
    
    def _separate_by_channel(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """按通道分轨"""
        result = {}
        for i, instrument in enumerate(midi_data.instruments):
            if instrument.notes:
                new_midi = pretty_midi.PrettyMIDI(resolution=midi_data.resolution)
                new_midi.instruments.append(instrument)
                new_midi.time_signature_changes = midi_data.time_signature_changes
                
                name = f"Channel_{i}"
                if instrument.name:
                    name = f"{name}_{instrument.name}"
                result[name] = new_midi
        return result
    
    def _separate_by_clustering(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """基于聚类分轨"""
        features = self.extract_features(midi_data)
        if not features:
            return {}
        
        if len(features) < self.config.n_clusters:
            return {"All": self._create_midi_from_features(features, midi_data, "All")}
        
        # 提取特征向量
        vectors = np.array([f.to_vector() for f in features])
        
        # 标准化
        mean = np.mean(vectors, axis=0)
        std = np.std(vectors, axis=0) + 1e-8
        normalized = (vectors - mean) / std
        
        # 应用权重
        weights = [
            self.config.feature_weights.get('pitch', 1.0),
            self.config.feature_weights.get('velocity', 0.5),
            self.config.feature_weights.get('duration', 0.5),
            self.config.feature_weights.get('timing', 0.8)
        ]
        weighted = normalized * np.array(weights)
        
        # K-means聚类
        centroids = self._kmeans_plus_plus(weighted, self.config.n_clusters)
        labels = self._assign_clusters(weighted, centroids)
        
        # 分组
        result = {}
        for cluster_id in range(self.config.n_clusters):
            cluster_features = [f for f, label in zip(features, labels) if label == cluster_id]
            if cluster_features:
                avg_pitch = np.mean([f.pitch for f in cluster_features])
                avg_velocity = np.mean([f.velocity for f in cluster_features])
                
                if avg_pitch < 48:
                    name = f"Cluster_{cluster_id}_Bass"
                elif avg_pitch > 72:
                    name = f"Cluster_{cluster_id}_High"
                elif avg_velocity > 80:
                    name = f"Cluster_{cluster_id}_Accent"
                else:
                    name = f"Cluster_{cluster_id}_Mid"
                
                result[name] = self._create_midi_from_features(cluster_features, midi_data, name)
        
        return result
    
    def _separate_by_program(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """按乐器程序分轨"""
        result = {}
        for instrument in midi_data.instruments:
            if not instrument.notes:
                continue
            
            new_midi = pretty_midi.PrettyMIDI(resolution=midi_data.resolution)
            new_midi.instruments.append(instrument)
            new_midi.time_signature_changes = midi_data.time_signature_changes
            
            try:
                program_name = pretty_midi.program_to_instrument_name(instrument.program)
            except:
                program_name = f"Prog_{instrument.program}"
            
            name = program_name
            if instrument.name:
                name = f"{name}_{instrument.name}"
            
            result[name] = new_midi
        
        return result
    
    def _separate_by_voice(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """声部分离"""
        features = self.extract_features(midi_data)
        if not features:
            return {}
        
        features.sort(key=lambda x: x.pitch)
        voices = self._detect_voices_by_overlap(features)
        
        if len(features) < 20:
            voices = self._simple_pitch_split(features)
        
        result = {}
        voice_names = ['Soprano', 'Alto', 'Tenor', 'Bass']
        
        for i, voice_notes in enumerate(voices):
            if voice_notes:
                name = voice_names[min(i, len(voice_names)-1)]
                result[name] = self._create_midi_from_features(voice_notes, midi_data, name)
        
        return result
    
    def _smart_separate(
        self, 
        midi_data: pretty_midi.PrettyMIDI
    ) -> Dict[str, pretty_midi.PrettyMIDI]:
        """智能分轨"""
        stats = self.analyze_midi(midi_data)
        
        if "error" in stats:
            return {}
        
        note_count = stats["note_count"]
        pitch_range = stats["pitch"]["range"]
        density = stats["density"]["mean"]
        instrument_count = len(midi_data.instruments)
        
        # 决策逻辑
        if note_count < 50:
            return self._separate_by_pitch_range(midi_data)
        elif pitch_range > 48 and note_count > 100:
            return self._separate_by_voice(midi_data)
        elif density > 8:
            return self._separate_chord_melody(midi_data)
        elif instrument_count > 4:
            return self._separate_by_program(midi_data)
        else:
            return self._separate_by_clustering(midi_data)
    
    def _detect_voices_by_overlap(
        self, 
        features: List[NoteFeature]
    ) -> List[List[NoteFeature]]:
        """基于音高重叠检测声部"""
        if not features:
            return []
        
        time_sorted = sorted(features, key=lambda x: x.start)
        voices = [[] for _ in range(self.config.max_voices)]
        
        for note in time_sorted:
            best_voice = -1
            best_score = float('inf')
            
            for i, voice in enumerate(voices):
                conflict = any(
                    n.start < note.end and note.start < n.end
                    for n in voice[-5:]
                )
                
                if not conflict:
                    if voice:
                        avg_pitch = np.mean([n.pitch for n in voice[-5:]])
                        score = abs(note.pitch - avg_pitch)
                    else:
                        score = 0
                    
                    if score < best_score:
                        best_score = score
                        best_voice = i
            
            if best_voice >= 0:
                voices[best_voice].append(note)
            else:
                voices[0].append(note)
        
        return [v for v in voices if v]
    
    def _simple_pitch_split(
        self, 
        features: List[NoteFeature]
    ) -> List[List[NoteFeature]]:
        """简单音高分割"""
        if not features:
            return []
        
        pitches = [f.pitch for f in features]
        min_pitch, max_pitch = min(pitches), max(pitches)
        pitch_range = max_pitch - min_pitch
        
        if pitch_range < 24:
            threshold = (min_pitch + max_pitch) / 2
            high = [f for f in features if f.pitch >= threshold]
            low = [f for f in features if f.pitch < threshold]
            return [high, low] if high and low else [features]
        else:
            step = pitch_range / 4
            voices = []
            for i in range(4):
                low = min_pitch + i * step
                high = min_pitch + (i + 1) * step
                voice = [f for f in features if low <= f.pitch < high]
                if voice:
                    voices.append(voice)
            return voices if voices else [features]
    
    def _kmeans_plus_plus(
        self, 
        data: np.ndarray, 
        k: int
    ) -> np.ndarray:
        """K-means++初始化"""
        n_samples, n_features = data.shape
        centroids = np.zeros((k, n_features))
        centroids[0] = data[np.random.randint(n_samples)]
        
        for i in range(1, k):
            distances = np.array([
                min(np.linalg.norm(point - c) for c in centroids[:i])
                for point in data
            ])
            probabilities = distances ** 2 / np.sum(distances ** 2)
            next_idx = np.random.choice(n_samples, p=probabilities)
            centroids[i] = data[next_idx]
        
        return centroids
    
    def _assign_clusters(
        self, 
        data: np.ndarray, 
        centroids: np.ndarray
    ) -> np.ndarray:
        """分配聚类"""
        labels = np.zeros(len(data), dtype=int)
        
        for _ in range(20):
            new_labels = np.array([
                np.argmin([np.linalg.norm(point - c) for c in centroids])
                for point in data
            ])
            
            if np.array_equal(labels, new_labels):
                break
            
            labels = new_labels
            
            for i in range(len(centroids)):
                cluster_points = data[labels == i]
                if len(cluster_points) > 0:
                    centroids[i] = np.mean(cluster_points, axis=0)
        
        return labels
    
    def analyze_midi(self, midi_data: pretty_midi.PrettyMIDI) -> Dict[str, Any]:
        """分析MIDI统计信息"""
        features = self.extract_features(midi_data)
        
        if not features:
            return {"error": "No notes found"}
        
        pitches = [f.pitch for f in features]
        velocities = [f.velocity for f in features]
        durations = [f.duration for f in features]
        
        times = np.arange(0, max(f.end for f in features), 1.0)
        densities = []
        for t in times[:60]:  # 只取前60秒
            count = sum(1 for f in features if f.start <= t < f.end)
            densities.append(count)
        
        return {
            "note_count": len(features),
            "duration": max(f.end for f in features),
            "pitch": {
                "min": min(pitches),
                "max": max(pitches),
                "mean": float(np.mean(pitches)),
                "std": float(np.std(pitches)),
                "range": max(pitches) - min(pitches)
            },
            "velocity": {
                "min": min(velocities),
                "max": max(velocities),
                "mean": float(np.mean(velocities)),
                "std": float(np.std(velocities))
            },
            "duration_stats": {
                "min": min(durations),
                "max": max(durations),
                "mean": float(np.mean(durations)),
                "std": float(np.std(durations))
            },
            "density": {
                "mean": float(np.mean(densities)),
                "max": max(densities) if densities else 0
            }
        }


def separate_midi_file(
    input_path: str,
    output_dir: str,
    strategy: SeparationStrategy = SeparationStrategy.SMART,
    config: Optional[SeparationConfig] = None
) -> List[str]:
    """便捷函数：分轨MIDI文件"""
    import os
    
    midi_data = pretty_midi.PrettyMIDI(input_path)
    
    if config is None:
        config = SeparationConfig(strategy=strategy)
    else:
        config.strategy = strategy
    
    separator = MIDITrackSeparator(config)
    separated = separator.separate(midi_data)
    
    output_files = []
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    os.makedirs(output_dir, exist_ok=True)
    
    for track_name, track_midi in separated.items():
        safe_name = "".join(c for c in track_name if c.isalnum() or c in "-_")
        output_path = os.path.join(output_dir, f"{base_name}_{safe_name}.mid")
        track_midi.write(output_path)
        output_files.append(output_path)
    
    return output_files
