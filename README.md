# 基于小波变换的图像处理系统

## 项目简介

本项目实现了一套**交互式二维离散小波变换（2D‑DWT）图像处理系统**，支持去噪、压缩、增强和融合四种主要功能。系统采用 **OpenCV + OpenGL/ImGui** 构建图形界面，对彩色图像进行 BGR 三通道独立处理；底层同时提供**手动实现**的 Haar/db4/db8 小波变换和基于 **wavelib** 的调库实现（db4‑lib, db8‑lib），并支持周期延拓与相位补偿，以保证理论上的完美重构。

项目已在 **Kodak Lossless True Color Image Suite** 数据集上进行全面实验，并给出了详尽的数值结果与分析。

---

## 功能

| 功能 | 描述 | 可调参数 |
|------|------|----------|
| **图像去噪** | 添加高斯/椒盐噪声 → 多层小波分解 → 细节子带软/硬阈值处理 → 重构 | 小波基、分解层数（2–5）、阈值类型、阈值大小 |
| **图像压缩** | 小波分解 → 按绝对值保留指定比例系数（其余置零）→ 重构 | 保留比例（5%, 10%, 20%, 50%）、分解层数 |
| **图像增强** | 独立调整低频（LL）和高频（LH, HL, HH）增益 | HF Gain, LF Gain |
| **图像融合** | 两幅同尺寸图像 → 相同小波基/层数分解 → 低频平均、高频取绝对值较大者 | 小波基、分解层数 |

**小波基**：Haar, db4 (手动), db8 (手动), db4‑lib (wavelib), db8‑lib (wavelib)

**边界处理**：周期延拓 + 相位补偿，与 PyWavelets `mode='periodization'` 数学等价。

---

## 项目结构

```text
project-root/
├── src/                    # C++ 源代码（含 ImGui 界面、小波引擎、OpenGL 可视化）
├── include/                # 头文件
├── lib/                    # 第三方库（如 wavelib）
├── scripts/                # Python 辅助脚本（偏移分析、残差图生成等）
├── figures/                # 实验输出图片（报告用）
├── report/                 # LaTeX 实验报告
├── CMakeLists.txt          # CMake 构建脚本
└── README.md               # 本文件
```

---

## 依赖

### C++ 部分
- **OpenCV** (≥ 4.x) – 图像读写、色彩转换
- **OpenGL** / **GLFW** / **GLEW** – 图形渲染
- **ImGui** (docking 分支) – 交互式 GUI
- **wavelib** (C 语言) – 作为 db4‑lib 和 db8‑lib 的正确参考实现
- **CMake** (≥ 3.10)

wavelib 已作为子模块或源码包含在 `lib/wavelib` 中，编译时自动链接。

### Python 部分（可选，用于错误分析）
- `numpy`
- `opencv-python`
- `scipy`
- `scikit-image`（仅部分脚本）

安装命令：
```bash
pip install numpy opencv-python scipy scikit-image
```

---

## 构建与运行

1. **克隆仓库**
   ```bash
   git clone <your-repo-url>
   cd <project-root>
   ```

2. **编译**
   ```bash
   mkdir build && cd build
   cmake ..
   make -j4
   ```

3. **运行**
   ```bash
   ./wavelet_image_processor
   ```

4. **GUI 使用说明**
   - 界面采用三栏水平布局（ImGui Columns）
   - 上方下拉菜单选择小波基（Haar | db4 | db8 | db4‑lib | db8‑lib）
   - 参数面板实时调整阈值、层数、保留比例、增强增益等
   - 结果显示在 OpenGL 窗口中，支持自由缩放与平移

---

## 实验结果概要

所有正式实验（去噪、压缩、增强、融合）均以 **wavelib 调库实现**（db4‑lib, db8‑lib）为基准，手动实现仅作对比。

| 小波基 | 完美重构 PSNR | 去噪 PSNR（软, T=0.1, σ=0.1） | 压缩 PSNR（保留10%） |
|--------|----------------|---------------------------|---------------------|
| Haar   | 43.24 dB       | 26.06 dB                 | 39.43 dB           |
| db4‑lib| 43.25 dB       | 26.07 dB                 | 40.58 dB           |
| db8‑lib| 43.24 dB       | 25.91 dB                 | 40.17 dB           |
| db4 手动 | 15.95 dB ❌    | 16.24 dB ❌              | 20.09 dB ❌        |
| db8 手动 | 13.47 dB ❌    | 13.84 dB ❌              | 16.91 dB ❌        |

**关键发现**：手动实现的 db4/db8 存在严重的结构性失真，无法通过简单的循环平移恢复（暴力搜索后 PSNR 仍仅 ~17 dB），因此所有实验均使用 db4‑lib 和 db8‑lib。

---

## 已知问题

- 手动实现的 **db4/db8 未达到完美重构**，其输出存在信号相关的失真（并非单纯的空间平移）。详见报告第 2.2 节及 Python 分析脚本。
- 该问题已被定位为滤波器非对称性、边界处理及下采样索引对齐的复合错误，当前工程中通过 `wavelib` 备选实现规避。
- 若需要修复手动实现，建议从单级 1D‑DWT 开始，逐系数对比 PyWavelets 或 wavelib 的输出。

---

## 补充工具（Python）

`scripts/` 目录下提供了用于分析手动实现误差的 Python 脚本：

- `estimate_shift.py` – 暴力搜索最优循环平移量（整数及亚像素）
- `generate_residual.py` – 生成对齐后的残差可视化图像

示例：
```bash
python scripts/estimate_shift.py --original figures/kodim01.png --reconstructed figures/recon_db4_manual.png
```

---

## 参考文献

- Daubechies, I. *Ten Lectures on Wavelets*. SIAM, 1992.
- Mallat, S. *A Wavelet Tour of Signal Processing*. Academic Press, 1999.
- wavelib: [https://github.com/rafat/wavelib](https://github.com/rafat/wavelib)
- PyWavelets: [https://pywavelets.readthedocs.io/](https://pywavelets.readthedocs.io/)

如有问题或建议，欢迎提交 Issue 或 Pull Request。
```
