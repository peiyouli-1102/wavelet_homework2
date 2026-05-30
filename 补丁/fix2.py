import numpy as np
import cv2

def brute_force_shift(original, reconstructed, max_shift=15):
    """
    暴力搜索整数平移 (dx, dy)，使 np.roll(recon, (dy, dx)) 与原始图像的 MSE 最小。
    返回 (dx, dy) 和对应的最小 MSE。
    dx: 水平平移量（正→右移），dy: 垂直平移量（正→下移）
    """
    if len(original.shape) == 3:
        orig_gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY).astype(np.float64)
        recon_gray = cv2.cvtColor(reconstructed, cv2.COLOR_BGR2GRAY).astype(np.float64)
    else:
        orig_gray = original.astype(np.float64)
        recon_gray = reconstructed.astype(np.float64)

    best_mse = float('inf')
    best_dx, best_dy = 0, 0
    for dx in range(-max_shift, max_shift + 1):
        for dy in range(-max_shift, max_shift + 1):
            aligned = np.roll(recon_gray, (dy, dx), axis=(0, 1))
            mse = np.mean((orig_gray - aligned) ** 2)
            if mse < best_mse:
                best_mse = mse
                best_dx, best_dy = dx, dy
    return best_dx, best_dy, best_mse

def create_residual_image(original, reconstructed, dx, dy, amplification=5.0):
    """
    计算对齐后的残差并放大可视化。
    返回一张 uint8 的彩色/灰度残差图，适合保存为 PNG。
    """
    # 对重构图像进行循环平移以对齐
    aligned = np.roll(reconstructed, (dy, dx), axis=(0, 1))

    # 计算残差：原图 - 对齐图
    residual = original.astype(np.float32) - aligned.astype(np.float32)

    # 放大差异，并映射到 [0, 255] 显示
    # 采用中灰(128)表示无差异，放大后 clip
    residual_vis = residual * amplification + 128.0
    residual_vis = np.clip(residual_vis, 0, 255).astype(np.uint8)

    return residual_vis

if __name__ == "__main__":
    # 读取图像（假设为 BGR 彩色，uint8）
    img_orig = cv2.imread("figures/kodim01.png")          # 原图
    img_recon_db4 = cv2.imread("figures/recon_db4_manual.png")  # db4 手动重构

    # 1. 暴力搜索最佳平移（仅用灰度图搜索，彩色图平移量相同）
    dx, dy, mse = brute_force_shift(img_orig, img_recon_db4, max_shift=15)
    print(f"db4 最佳平移 (dx, dy) = ({dx}, {dy}), MSE = {mse:.2f}")

    # 2. 生成彩色残差可视化图
    residual_img = create_residual_image(img_orig, img_recon_db4, dx, dy, amplification=5.0)

    # 3. 保存残差图
    output_path = "figures/bruteforce_align_failure.png"
    cv2.imwrite(output_path, residual_img)
    print(f"残差图已保存至 {output_path}")