"""
MIDI分轨工具 - GUI界面
基于tkinter的现代化图形界面
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import sys
from pathlib import Path
from typing import Optional
import threading
import time

# 导入核心模块
from midi_core import (
    MIDITrackSeparator, 
    SeparationConfig, 
    SeparationStrategy,
    separate_midi_file
)
from midi_visualizer import (
    generate_piano_roll_ascii,
    generate_density_curve,
    generate_pitch_histogram,
    generate_velocity_chart,
    analyze_separated_tracks
)

# 尝试导入pretty_midi
pretty_midi = None
try:
    import pretty_midi as pm
    pretty_midi = pm
    HAS_PRETTY_MIDI = True
except ImportError:
    HAS_PRETTY_MIDI = False


class MIDIVisualizerCanvas(tk.Canvas):
    """自定义可视化画布"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.configure(bg='#1e1e1e', highlightthickness=0)
        self.notes = []
        self.scale_x = 1.0
        self.scale_y = 1.0
        
    def draw_piano_roll(self, features, duration, min_pitch, max_pitch):
        """绘制钢琴卷帘"""
        self.delete("all")
        
        if not features:
            self.create_text(
                self.winfo_width() // 2, 
                self.winfo_height() // 2,
                text="No notes to display",
                fill="white",
                font=('Segoe UI', 12)
            )
            return
        
        width = self.winfo_width()
        height = self.winfo_height()
        
        pitch_range = max_pitch - min_pitch if max_pitch > min_pitch else 1
        
        # 绘制网格
        for i in range(0, height, 20):
            self.create_line(0, i, width, i, fill='#333333', width=1)
        
        # 绘制音符
        for feat in features:
            x1 = (feat.start / duration) * width if duration > 0 else 0
            x2 = (feat.end / duration) * width if duration > 0 else width
            y = height - ((feat.pitch - min_pitch) / pitch_range) * height
            
            # 根据力度选择颜色
            if feat.velocity > 80:
                color = '#4CAF50'
            elif feat.velocity > 50:
                color = '#2196F3'
            else:
                color = '#9E9E9E'
            
            self.create_rectangle(
                x1, y-3, x2, y+3,
                fill=color,
                outline='',
                stipple='gray50' if feat.velocity < 40 else ''
            )


class MIDISeparatorGUI:
    """MIDI分轨工具主界面"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("MIDI Separator - 智能分轨工具")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # 设置主题色
        self.bg_color = '#f5f5f5'
        self.accent_color = '#2196F3'
        self.text_color = '#333333'
        
        self.root.configure(bg=self.bg_color)
        
        # 数据
        self.current_midi = None
        self.current_file_path = None
        self.is_processing = False
        
        # 初始化UI
        self._setup_styles()
        self._create_widgets()
        
        # 检查依赖
        if not HAS_PRETTY_MIDI:
            messagebox.showwarning(
                "依赖缺失",
                "未安装pretty_midi库。请运行: pip install pretty_midi"
            )
    
    def _setup_styles(self):
        """设置ttk样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置样式
        style.configure(
            'Title.TLabel',
            font=('Segoe UI', 16, 'bold'),
            foreground=self.text_color
        )
        
        style.configure(
            'Subtitle.TLabel',
            font=('Segoe UI', 10),
            foreground='#666666'
        )
        
        style.configure(
            'Accent.TButton',
            font=('Segoe UI', 10, 'bold'),
            background=self.accent_color,
            foreground='white'
        )
        
        style.configure(
            'Card.TFrame',
            background='white',
            relief='solid',
            borderwidth=1
        )
        
        style.configure(
            'Horizontal.TProgressbar',
            thickness=20,
            background=self.accent_color
        )
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(
            title_frame,
            text="🎹 MIDI Separator",
            style='Title.TLabel'
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            title_frame,
            text="基于音符特征的智能分轨工具",
            style='Subtitle.TLabel'
        ).pack(side=tk.LEFT, padx=(10, 0), pady=5)
        
        # 内容区域（左右分割）
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧控制面板
        self._create_control_panel(content_frame)
        
        # 右侧可视化面板
        self._create_visualization_panel(content_frame)
        
        # 底部状态栏
        self._create_status_bar(main_frame)
    
    def _create_control_panel(self, parent):
        """创建左侧控制面板"""
        left_frame = ttk.Frame(parent, padding="10")
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # 文件选择卡片
        file_card = ttk.LabelFrame(left_frame, text="文件选择", padding="15")
        file_card.pack(fill=tk.X, pady=(0, 15))
        
        self.file_label = ttk.Label(
            file_card,
            text="未选择文件",
            foreground='#999999',
            wraplength=250
        )
        self.file_label.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(
            file_card,
            text="📁 选择MIDI文件",
            command=self._browse_file
        ).pack(fill=tk.X)
        
        # 分轨策略卡片
        strategy_card = ttk.LabelFrame(left_frame, text="分轨策略", padding="15")
        strategy_card.pack(fill=tk.X, pady=(0, 15))
        
        self.strategy_var = tk.StringVar(value="smart")
        
        strategies = [
            ("smart", "🧠 智能分轨（推荐）"),
            ("pitch_range", "🎵 按音高范围分轨"),
            ("velocity", "🔊 按力度分轨"),
            ("density", "📊 按音符密度分轨"),
            ("chord_melody", "🎼 和弦/旋律分离"),
            ("voice", "🎭 声部分离（SATB）"),
            ("clustering", "🔍 基于聚类分轨"),
            ("channel", "📻 按通道分轨"),
            ("program", "🎸 按乐器分轨"),
        ]
        
        for value, text in strategies:
            rb = ttk.Radiobutton(
                strategy_card,
                text=text,
                variable=self.strategy_var,
                value=value
            )
            rb.pack(anchor=tk.W, pady=2)
        
        # 高级设置卡片
        settings_card = ttk.LabelFrame(left_frame, text="高级设置", padding="15")
        settings_card.pack(fill=tk.X, pady=(0, 15))
        
        # 力度阈值
        ttk.Label(settings_card, text="力度阈值:").pack(anchor=tk.W)
        self.velocity_scale = ttk.Scale(
            settings_card,
            from_=0,
            to=127,
            orient=tk.HORIZONTAL
        )
        self.velocity_scale.set(64)
        self.velocity_scale.pack(fill=tk.X, pady=(0, 10))
        
        # 密度阈值
        ttk.Label(settings_card, text="密度阈值 (音符/秒):").pack(anchor=tk.W)
        self.density_scale = ttk.Scale(
            settings_card,
            from_=1,
            to=20,
            orient=tk.HORIZONTAL
        )
        self.density_scale.set(4)
        self.density_scale.pack(fill=tk.X, pady=(0, 10))
        
        # 聚类数量
        ttk.Label(settings_card, text="聚类数量:").pack(anchor=tk.W)
        self.cluster_spin = ttk.Spinbox(
            settings_card,
            from_=2,
            to=8,
            width=10
        )
        self.cluster_spin.set(4)
        self.cluster_spin.pack(fill=tk.X, pady=(0, 10))
        
        # 操作按钮
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.analyze_btn = ttk.Button(
            button_frame,
            text="📊 分析MIDI",
            command=self._analyze_midi,
            state=tk.DISABLED
        )
        self.analyze_btn.pack(fill=tk.X, pady=(0, 5))
        
        self.separate_btn = ttk.Button(
            button_frame,
            text="✂️ 开始分轨",
            command=self._start_separation,
            state=tk.DISABLED
        )
        self.separate_btn.pack(fill=tk.X)
    
    def _create_visualization_panel(self, parent):
        """创建右侧可视化面板"""
        right_frame = ttk.Notebook(parent)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Tab 1: 钢琴卷帘
        self.piano_frame = ttk.Frame(right_frame, padding="10")
        right_frame.add(self.piano_frame, text="🎹 钢琴卷帘")
        
        self.piano_canvas = MIDIVisualizerCanvas(
            self.piano_frame,
            width=700,
            height=300
        )
        self.piano_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Tab 2: 统计分析
        self.stats_frame = ttk.Frame(right_frame, padding="10")
        right_frame.add(self.stats_frame, text="📈 统计分析")
        
        self.stats_text = scrolledtext.ScrolledText(
            self.stats_frame,
            wrap=tk.WORD,
            font=('Consolas', 10),
            bg='#1e1e1e',
            fg='#00ff00',
            insertbackground='white'
        )
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        
        # Tab 3: 分轨结果
        self.result_frame = ttk.Frame(right_frame, padding="10")
        right_frame.add(self.result_frame, text="📁 分轨结果")
        
        self.result_text = scrolledtext.ScrolledText(
            self.result_frame,
            wrap=tk.WORD,
            font=('Segoe UI', 10),
            bg='white'
        )
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        # Tab 4: 日志
        self.log_frame = ttk.Frame(right_frame, padding="10")
        right_frame.add(self.log_frame, text="📝 日志")
        
        self.log_text = scrolledtext.ScrolledText(
            self.log_frame,
            wrap=tk.WORD,
            font=('Consolas', 9),
            bg='#2d2d2d',
            fg='#cccccc',
            height=10
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
    
    def _create_status_bar(self, parent):
        """创建状态栏"""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.progress = ttk.Progressbar(
            status_frame,
            mode='determinate',
            length=200
        )
        self.progress.pack(side=tk.LEFT, padx=(0, 10))
        
        self.status_label = ttk.Label(
            status_frame,
            text="就绪",
            foreground='#666666'
        )
        self.status_label.pack(side=tk.LEFT)
    
    def _log(self, message: str):
        """添加日志"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
    
    def _browse_file(self):
        """浏览文件"""
        file_path = filedialog.askopenfilename(
            title="选择MIDI文件",
            filetypes=[
                ("MIDI files", "*.mid *.midi"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            self.current_file_path = file_path
            self.file_label.config(
                text=os.path.basename(file_path),
                foreground=self.text_color
            )
            self._log(f"已选择文件: {file_path}")
            
            # 加载MIDI
            try:
                if not HAS_PRETTY_MIDI or pretty_midi is None:
                    messagebox.showerror("错误", "请先安装pretty_midi: pip install pretty_midi")
                    return
                self.current_midi = pretty_midi.PrettyMIDI(file_path)  # type: ignore
                self._log("MIDI文件加载成功")
                
                self.analyze_btn.config(state=tk.NORMAL)
                self.separate_btn.config(state=tk.NORMAL)
                
                # 自动分析
                self._analyze_midi()
                
            except Exception as e:
                messagebox.showerror("错误", f"无法加载MIDI文件:\n{str(e)}")
                self._log(f"加载失败: {str(e)}")
    
    def _analyze_midi(self):
        """分析MIDI文件"""
        if not self.current_midi:
            return
        
        self._log("开始分析MIDI...")
        self.status_label.config(text="分析中...")
        
        try:
            separator = MIDITrackSeparator()
            stats = separator.analyze_midi(self.current_midi)
            features = separator.extract_features(self.current_midi)
            
            if "error" in stats:
                self.stats_text.delete(1.0, tk.END)
                self.stats_text.insert(tk.END, "错误: " + stats["error"])
                return
            
            # 显示统计信息
            self.stats_text.delete(1.0, tk.END)
            
            info_text = f"""
╔══════════════════════════════════════════════════════════╗
║                    MIDI 文件分析结果                      ║
╚══════════════════════════════════════════════════════════╝

📊 基本信息:
  • 音符总数: {stats['note_count']}
  • 总时长: {stats['duration']:.2f} 秒
  • 乐器轨道数: {len(self.current_midi.instruments)}

🎵 音高统计:
  • 范围: {stats['pitch']['min']} - {stats['pitch']['max']} (MIDI note)
  • 跨度: {stats['pitch']['range']} 半音
  • 平均值: {stats['pitch']['mean']:.1f}
  • 标准差: {stats['pitch']['std']:.1f}

🔊 力度统计:
  • 范围: {stats['velocity']['min']} - {stats['velocity']['max']}
  • 平均值: {stats['velocity']['mean']:.1f}
  • 标准差: {stats['velocity']['std']:.1f}

⏱️ 时值统计:
  • 最短: {stats['duration_stats']['min']:.3f} 秒
  • 最长: {stats['duration_stats']['max']:.3f} 秒
  • 平均: {stats['duration_stats']['mean']:.3f} 秒

📈 密度统计:
  • 平均密度: {stats['density']['mean']:.2f} 音符/秒
  • 峰值密度: {stats['density']['max']} 音符/秒
"""
            self.stats_text.insert(tk.END, info_text)
            
            # 生成ASCII可视化
            self.stats_text.insert(tk.END, "\n" + "="*60 + "\n")
            self.stats_text.insert(tk.END, "\n【钢琴卷帘预览】\n")
            self.stats_text.insert(tk.END, generate_piano_roll_ascii(self.current_midi, width=58, height=12))
            
            self.stats_text.insert(tk.END, "\n\n【音符密度曲线】\n")
            self.stats_text.insert(tk.END, generate_density_curve(self.current_midi, width=58, height=6))
            
            self.stats_text.insert(tk.END, "\n\n【音高分布】\n")
            self.stats_text.insert(tk.END, generate_pitch_histogram(self.current_midi, width=30))
            
            self.stats_text.insert(tk.END, "\n\n【力度分布】\n")
            self.stats_text.insert(tk.END, generate_velocity_chart(self.current_midi, width=35))
            
            # 绘制图形化钢琴卷帘
            if features:
                pitches = [f.pitch for f in features]
                self.piano_canvas.draw_piano_roll(
                    features,
                    stats['duration'],
                    min(pitches),
                    max(pitches)
                )
            
            self._log("分析完成")
            self.status_label.config(text="分析完成")
            
        except Exception as e:
            messagebox.showerror("错误", f"分析失败:\n{str(e)}")
            self._log(f"分析失败: {str(e)}")
            self.status_label.config(text="分析失败")
    
    def _start_separation(self):
        """开始分轨"""
        if not self.current_midi or not self.current_file_path:
            messagebox.showwarning("警告", "请先选择MIDI文件")
            return
        
        # 选择输出目录
        output_dir = filedialog.askdirectory(title="选择输出目录")
        if not output_dir:
            return
        
        # 禁用按钮
        self.separate_btn.config(state=tk.DISABLED)
        self.analyze_btn.config(state=tk.DISABLED)
        self.is_processing = True
        
        # 在新线程中处理
        thread = threading.Thread(
            target=self._process_separation,
            args=(output_dir,)
        )
        thread.daemon = True
        thread.start()
    
    def _process_separation(self, output_dir: str):
        """处理分轨（后台线程）"""
        try:
            self.root.after(0, lambda: self.status_label.config(text="分轨中..."))
            self.root.after(0, lambda: self.progress.start(10))
            
            # 获取策略
            strategy_map = {
                "smart": SeparationStrategy.SMART,
                "pitch_range": SeparationStrategy.BY_PITCH_RANGE,
                "velocity": SeparationStrategy.BY_VELOCITY,
                "density": SeparationStrategy.BY_DENSITY,
                "chord_melody": SeparationStrategy.BY_CHORD_MELODY,
                "voice": SeparationStrategy.BY_VOICE,
                "clustering": SeparationStrategy.BY_CLUSTERING,
                "channel": SeparationStrategy.BY_CHANNEL,
                "program": SeparationStrategy.BY_PROGRAM,
            }
            
            strategy = strategy_map.get(self.strategy_var.get(), SeparationStrategy.SMART)
            
            # 创建配置
            config = SeparationConfig(
                strategy=strategy,
                velocity_threshold=int(self.velocity_scale.get()),
                density_threshold=self.density_scale.get(),
                n_clusters=int(self.cluster_spin.get())
            )
            
            self.root.after(0, lambda: self._log(f"使用策略: {strategy.value}"))
            
            # 执行分轨
            file_path = self.current_file_path
            if file_path is None:
                self.root.after(0, lambda: messagebox.showerror("错误", "未选择文件"))
                return
            output_files = separate_midi_file(
                file_path,
                output_dir,
                strategy=strategy,
                config=config
            )
            
            self.root.after(0, lambda: self.progress.stop())
            self.root.after(0, lambda: self.progress.config(value=100))
            
            # 显示结果
            self.root.after(0, lambda: self._show_separation_result(output_files, output_dir))
            
            self.root.after(0, lambda: self._log(f"分轨完成，生成 {len(output_files)} 个文件"))
            self.root.after(0, lambda: self.status_label.config(text="分轨完成"))
            
        except Exception as e:
            self.root.after(0, lambda: self.progress.stop())
            self.root.after(0, lambda: messagebox.showerror("错误", f"分轨失败:\n{str(e)}"))
            self.root.after(0, lambda: self._log(f"分轨失败: {str(e)}"))
            self.root.after(0, lambda: self.status_label.config(text="分轨失败"))
        
        finally:
            self.root.after(0, lambda: self.separate_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.analyze_btn.config(state=tk.NORMAL))
            self.is_processing = False
    
    def _show_separation_result(self, output_files: list, output_dir: str):
        """显示分轨结果"""
        self.result_text.delete(1.0, tk.END)
        
        result_text = f"""
╔══════════════════════════════════════════════════════════╗
║                    分轨完成 ✓                             ║
╚══════════════════════════════════════════════════════════╝

📁 输出目录: {output_dir}

🎵 生成文件列表:
"""
        
        for i, file_path in enumerate(output_files, 1):
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path) / 1024  # KB
            result_text += f"  {i}. {file_name} ({file_size:.1f} KB)\n"
        
        result_text += f"\n共计: {len(output_files)} 个轨道\n"
        result_text += "\n" + "="*60 + "\n"
        
        self.result_text.insert(tk.END, result_text)
        
        # 询问是否打开文件夹
        if messagebox.askyesno("完成", "分轨完成！是否打开输出文件夹？"):
            os.startfile(output_dir)


def main():
    """主函数"""
    root = tk.Tk()
    
    # 设置DPI感知
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    
    app = MIDISeparatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
