# MIDI Separator GUI

A smart MIDI track separation tool with modern GUI interface, featuring multiple separation strategies based on note characteristics.

## Features

### 🎹 Track Separation Strategies

This tool supports 9 different separation strategies:

#### 1. 🧠 Smart Separation (Recommended)
- Automatically analyzes MIDI content and selects the best separation strategy
- Decision based on: note count, pitch range, density metrics
- Zero configuration required - ideal for beginners

#### 2. 🎵 By Pitch Range
- Separates notes into Bass/Mid/High pitch ranges
- Default ranges: Low (0-48), Mid (48-72), High (72-128)
- Configurable custom ranges
- Best for: Piano arrangements, orchestral music

#### 3. 🔊 By Velocity
- Separates notes based on playing intensity
- Configurable velocity threshold (default: 64)
- Separates into Soft/Loud groups
- Best for: Emphasizing accents, dynamics analysis

#### 4. 📊 By Note Density
- Separates based on note density over time
- Configurable time window and density threshold
- Identifies dense vs sparse passages
- Best for: Arrangements with varied complexity

#### 5. 🎼 Chord/Melody Separation
- Automatically identifies chords and melodic lines
- Based on time tolerance and pitch analysis
- Groups simultaneous notes as chords
- Best for: Music analysis, arrangement study

#### 6. 🎭 Voice Separation (SATB)
- Sophisticated algorithm for vocal/instrumental parts
- Soprano, Alto, Tenor, Bass separation
- Based on pitch overlap detection
- Best for: Choral music, piano reductions

#### 7. 🔍 Clustering-based
- Uses K-means clustering algorithm
- Multi-feature weighted analysis
- Configurable cluster count (2-8)
- Best for: Complex MIDI with no clear structure

#### 8. 📻 By Channel
- Preserves original MIDI channel separation
- Each channel becomes a separate track
- Minimal processing - preserves original structure
- Best for: Multi-timbral MIDI files

#### 9. 🎸 By Program
- Separates by MIDI program/instrument number
- Group notes by instrument type
- Maintains original instrument assignments
- Best for: Orchestral MIDI, multi-instrument files

### 📊 Visualization Features

- **🎹 Piano Roll** - Graphical display of note distribution
- **📈 ASCII Statistics** - Density curves, pitch/velocity histograms
- **📁 Separation Preview** - Generated file list display
- **📊 Statistical Analysis** - Note count, pitch range, velocity stats

### 🎨 Modern GUI Features

- Clean, intuitive interface design
- Real-time progress tracking
- File management operations
- Dark theme optimized for long sessions
- Multi-tabbed workspace
- Responsive layout

## Installation

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install pretty_midi numpy
```

### Launch Application

**Windows:**
```bash
start.bat
```

Or:
```bash
python main_gui.py
```

**Linux/macOS:**
```bash
chmod +x start.sh
./start.sh
```

Or:
```bash
python3 main_gui.py
```

## Usage Guide

### Step 1: Select MIDI File
- Click the "📁 Select MIDI File" button
- Supported formats: `.mid`, `.midi`
- File is automatically analyzed upon loading

### Step 2: View Analysis
- Program automatically extracts MIDI information
- View detailed statistics in "Analysis" tab:
  - Note count
  - Pitch range (min/max)
  - Velocity statistics
  - Duration metrics
  - Density analysis

### Step 3: Choose Separation Strategy
- Select from 9 available strategies in left panel
- Recommended: Start with "Smart Separation"
- Strategy affects output quality significantly

### Step 4: Adjust Parameters (Optional)

#### Velocity Threshold
- Range: 0-127
- Default: 64
- Separates notes above/below threshold

#### Density Threshold
- Range: 1-20 notes/second
- Default: 4 notes/second
- Determines dense/sparse boundary

#### Cluster Count
- Range: 2-8 clusters
- Default: 4
- Only applies to clustering strategy

### Step 5: Start Separation
- Click "✂️ Start Separation" button
- Select output directory
- Wait for processing to complete

### Step 6: View Results
- Results displayed in "Results" tab
- Shows generated file list
- File sizes and track counts
- Option to open output folder

## Algorithm Details

### Feature Extraction

Each note is converted to a 4-dimensional feature vector:

```python
class NoteFeature:
    pitch: int          # MIDI note number (0-127)
    velocity: int       # Note intensity (0-127)
    start: float        # Start time (seconds)
    end: float          # End time (seconds)
    duration: float     # Note duration (seconds)
    channel: int        # MIDI channel
    program: int        # Instrument program number
```

### K-means++ Clustering

The clustering algorithm uses K-means++ initialization:

```python
def _kmeans_plus_plus(data, k):
    # 1. Randomly select first centroid
    centroids[0] = data[random]
    
    # 2. Select subsequent centroids by distance probability
    for i in range(1, k):
        distances = [...]  # Distance to nearest centroid
        probabilities = distances ** 2 / sum(distances ** 2)
        centroids[i] = data[random_choice(probabilities)]
```

**Algorithm Steps:**
1. Extract 4D feature vectors from all notes
2. Standardize features (z-score normalization)
3. Apply feature weights
4. Initialize centroids using K-means++
5. Iterative assignment and update (max 20 iterations)
6. Generate output MIDI files per cluster

### Feature Weights

```python
feature_weights = {
    'pitch': 1.0,      # Highest weight for pitch
    'velocity': 0.5,   # Velocity importance
    'duration': 0.5,   # Duration influence
    'timing': 0.8      # Time position weight
}
```

### Voice Detection Algorithm

Greedy algorithm based on pitch overlap:

```python
def _detect_voices_by_overlap(features):
    time_sorted = sorted(features, key=lambda x: x.start)
    voices = [[] for _ in range(max_voices)]
    
    for note in time_sorted:
        # Find best voice without overlap conflict
        best_voice = find_voice_with_min_pitch_distance()
        
        if best_voice >= 0:
            voices[best_voice].append(note)
        else:
            voices[0].append(note)  # Default voice
```

### Smart Decision Logic

```python
if note_count < 50:
    return BY_PITCH_RANGE
elif pitch_range > 48 and note_count > 100:
    return BY_VOICE
elif density > 8:
    return BY_CHORD_MELODY
elif instrument_count > 4:
    return BY_PROGRAM
else:
    return BY_CLUSTERING
```

### Chord/Melody Detection

```python
CHORD_TIME_TOLERANCE = 0.05  # seconds
MELODY_MIN_INTERVAL = 0.1   # seconds

for quantized_time in time_groups:
    if len(group) >= 3:
        # Multiple notes = chord
        chord_features.extend(group)
    elif len(group) == 1:
        # Single note = melody
        melody_features.extend(group)
    else:
        # Decide by average pitch
        avg_pitch = mean([f.pitch for f in group])
        if avg_pitch > 60:
            melody_features.extend(group)
        else:
            chord_features.extend(group)
```

## Configuration

### Custom Pitch Ranges

Modify `SeparationConfig` in code:

```python
config = SeparationConfig(
    pitch_ranges=[
        (0, 36),     # Ultra low
        (36, 48),    # Low
        (48, 60),    # Mid
        (60, 72),    # High
        (72, 84),    # Ultra high
        (84, 128)    # Extreme high
    ]
)
```

### Custom Clustering Weights

```python
config = SeparationConfig(
    n_clusters=6,
    feature_weights={
        'pitch': 2.0,     # Emphasize pitch
        'velocity': 0.3,  # De-emphasize velocity
        'duration': 1.0,
        'timing': 0.5
    }
)
```

## Use Cases

- **🎵 Music Production** - Separate chords and melody for individual editing
- **🎮 Game Development** - Split by pitch range for different instruments
- **📊 Music Analysis** - Extract voices for detailed study
- **📚 Education** - Separate parts for ear training
- **🧹 MIDI Cleanup** - Reorganize cluttered MIDI files
- **🎼 Arrangement** - Split multi-instrument arrangements

## Project Structure

```
MIDI_Separator_GUI/
├── main_gui.py           # Main GUI application
├── midi_core.py          # Core separation algorithms
├── midi_visualizer.py   # Visualization module
├── requirements.txt       # Dependencies
├── start.bat            # Windows launch script
├── start.sh             # Linux/macOS launch script
├── README.md            # Documentation (English)
└── README_CN.md        # Documentation (Chinese)
```

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| pretty_midi | >=0.9.0 | MIDI file parsing and generation |
| numpy | >=1.21.0 | Numerical computing and clustering |

## Troubleshooting

### Common Issues

**Issue**: "No notes found" error
- **Solution**: Ensure MIDI file contains valid note_on events
- Check file is not empty or corrupted

**Issue**: Poor clustering results
- **Solution**: Increase note count (recommend >50 notes)
- Try different strategies for your music type

**Issue**: Voice separation not working
- **Solution**: Music should have clear vocal/instrumental structure
- Try SATB strategy for choral music
- Adjust max_voices parameter

**Issue**: Memory errors with large files
- **Solution**: Process files in smaller batches
- Close other memory-intensive applications

### Performance Tips

- Restart application between large file processing
- Use clustering strategy for files with 50-500 notes
- Use voice separation for files with clear structure
- Smaller cluster counts process faster

## Technical Features

- **Multi-threaded Processing**: UI remains responsive during separation
- **Feature Vector Analysis**: 4-dimensional note characterization
- **Z-score Normalization**: Balanced feature contribution
- **K-means++ Initialization**: Stable, fast convergence
- **Configurable Parameters**: Flexible strategy customization
- **MIDI Standard Compliance**: Outputs valid MIDI files

## Version History

### v1.0.0
- ✨ Initial release
- 🎹 9 separation strategies
- 📊 Visualization features
- 🎨 Modern GUI interface
- 🖱️ File management
- 📈 Statistical analysis

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit Issues and Pull Requests.

## Support

For questions, issues, or suggestions:
- Check the troubleshooting section above
- Review algorithm documentation
- Submit detailed bug reports with sample MIDI files

---

**Happy MIDI Separating!** 🎵

---

## Quick Reference

### Strategies Summary

| Strategy | Best For | Complexity |
|----------|----------|------------|
| Smart | General use | Auto |
| Pitch Range | Piano, orchestral | Low |
| Velocity | Dynamics | Low |
| Density | Complex passages | Low |
| Chord/Melody | Analysis | Medium |
| Voice (SATB) | Choral, piano | High |
| Clustering | Complex MIDI | High |
| Channel | Multi-timbral | None |
| Program | Orchestral | None |

### Parameter Ranges

| Parameter | Min | Max | Default |
|-----------|-----|-----|---------|
| Velocity Threshold | 0 | 127 | 64 |
| Density Threshold | 1 | 20 | 4 |
| Cluster Count | 2 | 8 | 4 |
| Max Voices | 2 | 8 | 4 |

### Feature Weights

| Feature | Default | Range |
|---------|---------|-------|
| Pitch | 1.0 | 0-3 |
| Velocity | 0.5 | 0-2 |
| Duration | 0.5 | 0-2 |
| Timing | 0.8 | 0-2 |
