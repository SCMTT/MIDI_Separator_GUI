# MIDI Separator 项目结构

```
MIDI_Separator_GUI/
│
├── main_gui.py              # GUI主程序（启动入口）
│   ├── 使用tkinter创建现代化界面
│   ├── 包含文件选择、策略选择、参数调整
│   ├── 可视化钢琴卷帘和统计分析
│   └── 后台线程处理防止界面卡顿
│
├── midi_core.py             # 分轨核心算法
│   ├── MIDITrackSeparator类 - 主分轨器
│   ├── 9种分轨策略实现
│   ├── K-means聚类算法
│   ├── 声部检测算法
│   └── MIDI分析统计功能
│
├── midi_visualizer.py       # 可视化模块
│   ├── ASCII钢琴卷帘图
│   ├── 音符密度曲线
│   ├── 音高分布直方图
│   └── 力度分布图表
│
├── start.bat               # Windows启动脚本
├── start.sh                # Linux/Mac启动脚本
│
├── requirements.txt        # Python依赖
│   ├── pretty_midi>=0.9.0
│   └── numpy>=1.21.0
│
└── README.md              # 项目说明文档

```

## 启动方式

### Windows
```bash
cd MIDI_Separator_GUI
start.bat
```

### Linux/Mac
```bash
cd MIDI_Separator_GUI
chmod +x start.sh
./start.sh
```

### Python直接启动
```bash
cd MIDI_Separator_GUI
python main_gui.py
```

## 功能流程

1. **选择MIDI文件** → 自动加载并分析
2. **查看分析结果** → 在"统计分析"标签页
3. **选择分轨策略** → 左侧面板选择
4. **调整参数** → 力度/密度/聚类数量
5. **开始分轨** → 选择输出目录
6. **查看结果** → 生成文件列表

## 算法特点

- 智能决策系统根据MIDI内容自动选择最佳策略
- K-means++聚类初始化确保聚类质量
- 基于音高重叠的声部检测算法
- 多线程处理防止GUI卡顿
