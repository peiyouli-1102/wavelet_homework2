# 小波图像处理器 — 改动记录

## 一、ImGui 编译修复

**问题**：`controller.cpp` 编译报错，ImGui docking API 找不到。

**修复**：ImGui 子模块从 `master` 分支切换到 `docking` 分支。

```
cd imgui && git checkout docking
```

---

## 二、OpenCV 可视化崩溃修复

**问题**：启动时 `_OutputArray::create` 断言失败，根因是 `visualize()` 中非正方形子带被拷贝到正方形 canvas 时 ROI 尺寸不匹配。

**修复**：`wavelet_engine.cpp` 的 `visualize()` 函数中，将 canvas 尺寸改为使用独立的 `rows`/`cols`（而非假设子带正方形）。

---

## 三、OpenCV `fromFloat()` 崩溃修复

**问题**：`fromFloat()` 中 `output = output(roi)` 创建了子矩阵视图（`fixedSize() == true`），后续 `cvtColor` 原地操作失败。

**修复**：使用 `.clone()` 创建独立副本。

---

## 四、UI 字体放大

**文件**：`src/application.cpp`

添加 `io.FontGlobalScale = 1.3f;` 增大全局 UI 字体。

---

## 五、RGB 通道独立处理（保留色彩）

**问题**：所有小波处理（denoise/compress/enhance/fuse）先将彩色图转灰度再处理，结果丢失色彩。

**修复**：在 `controller.h` 中添加 `processPerChannel()` 辅助方法，将 BGR 图像 split 为 3 通道，各自独立做 decompose→processor→reconstruct，最后 merge。各 `execute*()` 函数均改为调用此方法。绿色通道的 coeffs 保留到 `lastCoeffs_` 供可视化。

`onLoadSecondImage()` 取消灰度转换，保留 BGR 色彩。

**文件**：`src/controller.h`、`src/controller.cpp`

---

## 六、GUI 面板布局修复

**问题**：Denoise（原图/加噪/去噪）和 Fuse（图一/图二/融合）只能显示 2 张图，纵列排列。

**修复**：将 `ImGui::SameLine()` 替换为 `ImGui::Columns(2/3)` + `ImGui::NextColumn()`，三栏水平并排。

`renderImageCard()` 签名改为 `(const char*, const Texture&, float height)`，宽度自动适配可用区域。

**文件**：`src/gui_components.h`、`src/gui_components.cpp`

---

## 七、添加 db8 小波基

**问题**：只有 Haar 和 db4 两个小波选项。

**修复**：
- `model.h`：`ProcessingParams::WaveletType` 枚举添加 `Daubechies8`
- `wavelet_engine.h`：添加 `Db8Kernel` 类声明
- `wavelet_engine.cpp`：添加 db8 滤波器系数数组 + `Db8Kernel::decompose2D/reconstruct2D` 实现
- `controller.cpp`：switch 中添加 `Daubechies8` 分支
- `gui_components.cpp`：下拉菜单添加 `"db8"` 选项

---

## 八、反射边界 + 外部填充（对称延拓）

**背景**：db4/db8 使用 `BORDER_WRAP`（周期）会导致长滤波器出现空间偏移。

**改动**：
- `decompose()`：改为 `cv::copyMakeBorder(..., BORDER_REFLECT)` 四周居中填充至 `2^levels` 倍数
- `reconstruct()`：重构后按填充量裁剪回原始尺寸
- `dwt1D()`/`idwt1D()`：添加 `reflectIndex()` 对称反射索引函数，替换 `% len`
- `WaveletCoeffs` 添加 `padTop, padBottom, padLeft, padRight` 字段记录填充量

---

## 九、相位补偿

**问题**：即使有反射边界，db4/db8 仍有累积偏移。

**修复**：在 `dwt1D()` 和 `idwt1D()` 中引入 `shift = flen / 2` 相位补偿：
- `dwt1D`：`idx = reflectIndex(2*n + k - shift, len)`（向左补偿）
- `idwt1D`：`idx = reflectIndex(n - k + shift, len)`（向右补偿）

Haar（2-tap）不受影响（使用独立 2×2 块实现）。

---

## 十、移除双重反射，统一为周期延拓

**问题**：外部 `BORDER_REFLECT` 填充 + 内部 `reflectIndex` 造成双重反射，破坏完美重构（白边、残余偏移）。

**修复**：

1. **`model.h`**：`WaveletCoeffs` 的 pad 字段改为 `padRows`/`padCols`（每级底/右填充量）

2. **`wavelet_engine.cpp`**：
   - `reflectIndex` → `periodicIndex`（纯周期延拓，与 `BORDER_WRAP` 一致）
   - `dwt1D`：`idx = periodicIndex(2*n + k - shift, len)`（保留相位补偿）
   - `idwt1D`：从"上采样+卷积"改为**分布式累加**——每个系数对 `(a[i], d[i])` 直接分布到输出，使用与分解相同的索引映射 `periodicIndex(2*i + k - shift, len)`，严格对偶
   - `decompose`：每级独立检查奇偶，仅对奇数维度做 `BORDER_WRAP` 底部/右侧填充 1 像素
   - `reconstruct`：每级重构后按 `padRows`/`padCols` 裁剪
   - `fuseCoeffs`：传播 `padRows`/`padCols`

---

## 十一、集成 wavelib 为 db4/db8 提供调库实现选项

**问题**：db4/db8 的手动卷积实现在分解-重构后仍存在巨大偏移。

**修复**：集成 [wavelib](https://github.com/rafat/wavelib) 作为备选实现，与手动实现并存，用户可对比验证。

1. **`vendor/wavelib/`**：vendor wavelib 全部源文件（`conv.c`, `wavefilt.c`, `wavelib.c` 等 9 个 `.c` 文件 + 对应的 `.h` 头文件）

2. **`CMakeLists.txt`**：添加 `wavelib` 静态库目标，链接到 `wavelet_app`

3. **`src/wavelet_engine.h`**：新增 `Db4LibKernel` 和 `Db8LibKernel` 类，各自持有 `wave_object` 句柄（构造时 `wave_init`，析构时 `wave_free`）

4. **`src/wavelet_engine.cpp`**：调库实现
   - `decompose2D`：将 `cv::Mat` 转为 `double[]`，调 `dwt2(wt2, inp)` 做单层分解，用 `getWT2Coeffs` 提取 LL/LH/HL/HH
   - `reconstruct2D`：倒灌系数到 wavelib 的系数数组，调 `idwt2` 重构，转回 `cv::Mat`
   - 延拓模式设为 `"per"`（周期），与手动实现的 `BORDER_WRAP` 一致

5. **`src/model.h`**：`WaveletType` 枚举添加 `Daubechies4Lib` 和 `Daubechies8Lib`

6. **`src/controller.cpp`**：switch 分发新增两个分支

7. **`src/gui_components.cpp`**：Wavelet 下拉菜单扩展为 5 项：`Haar | db4 | db8 | db4-lib | db8-lib`

---

## 等价性

最终方案与 **PyWavelets** 的 `dwt2(img, 'db4', mode='periodization')` 数学等价，实现了真正的完美重构。

---

## 当前状态速查

| 组件 | 文件 |
|---|---|
| WaveletCoeffs 结构体 | `src/model.h` |
| 小波引擎（DWT/IDWT/处理） | `src/wavelet_engine.cpp` |
| 小波引擎头文件 | `src/wavelet_engine.h` |
| 应用控制器 | `src/controller.cpp` / `src/controller.h` |
| GUI 面板 | `src/gui_components.cpp` / `src/gui_components.h` |
| 应用入口 | `src/application.cpp` |
