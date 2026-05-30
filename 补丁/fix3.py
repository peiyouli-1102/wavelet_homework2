import numpy as np
import cv2
from scipy.ndimage import shift as ndshift

def brute_force_shift_int(original, reconstructed, max_shift=15):
    """整数暴力搜索（灰度），返回 (dx, dy, mse)"""
    if len(original.shape) == 3:
        orig_gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY).astype(np.float64)
        recon_gray = cv2.cvtColor(reconstructed, cv2.COLOR_BGR2GRAY).astype(np.float64)
    else:
        orig_gray = original.astype(np.float64)
        recon_gray = reconstructed.astype(np.float64)

    best_dx, best_dy, best_mse = 0, 0, float('inf')
    for dx in range(-max_shift, max_shift + 1):
        for dy in range(-max_shift, max_shift + 1):
            aligned = np.roll(recon_gray, (dy, dx), axis=(0, 1))
            mse = np.mean((orig_gray - aligned) ** 2)
            if mse < best_mse:
                best_mse = mse
                best_dx, best_dy = dx, dy
    return best_dx, best_dy, best_mse

def subpixel_search_around(original, reconstructed, center_dx, center_dy,
                           span=2.0, step=0.1):
    """
    在 (center_dx, center_dy) 附近进行亚像素网格搜索。
    使用 scipy.ndimage.shift 进行周期平移 (mode='wrap')，三次样条插值。
    返回 (best_dx, best_dy, best_mse) 浮点数。
    """
    if len(original.shape) == 3:
        orig_gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY).astype(np.float64)
        recon_gray = cv2.cvtColor(reconstructed, cv2.COLOR_BGR2GRAY).astype(np.float64)
    else:
        orig_gray = original.astype(np.float64)
        recon_gray = reconstructed.astype(np.float64)

    best_mse = float('inf')
    best_dx, best_dy = 0.0, 0.0

    num_steps = int(2 * span / step) + 1
    offsets = np.linspace(-span, span, num_steps)

    for off_dx in offsets:
        for off_dy in offsets:
            dx = center_dx + off_dx
            dy = center_dy + off_dy
            # shift 的输入是 (图像, [dy, dx], mode='wrap', order=3)
            shifted = ndshift(recon_gray, [dy, dx], mode='wrap', order=3)
            mse = np.mean((orig_gray - shifted) ** 2)
            if mse < best_mse:
                best_mse = mse
                best_dx, best_dy = dx, dy
    return best_dx, best_dy, best_mse

def align_and_evaluate(original, reconstructed, dx, dy):
    """使用亚像素平移对齐彩色图像，并计算全图 MSE 和 PSNR"""
    if len(original.shape) == 3:
        aligned = np.zeros_like(reconstructed, dtype=np.float64)
        for c in range(3):
            aligned[:,:,c] = ndshift(reconstructed[:,:,c].astype(np.float64),
                                     [dy, dx], mode='wrap', order=3)
    else:
        aligned = ndshift(reconstructed.astype(np.float64),
                          [dy, dx], mode='wrap', order=3)

    diff = original.astype(np.float64) - aligned
    mse = np.mean(diff ** 2)
    psnr = float('inf') if mse == 0 else 10 * np.log10(255.0**2 / mse)
    return mse, psnr, aligned

def residual_image(original, aligned, amplification=5.0):
    """生成残差可视化图，中灰=128表示无误差"""
    residual = original.astype(np.float32) - aligned.astype(np.float32)
    residual_vis = residual * amplification + 128.0
    residual_vis = np.clip(residual_vis, 0, 255).astype(np.uint8)
    return residual_vis

if __name__ == "__main__":
    img_orig = cv2.imread("figures/kodim01.png")
    img_recon_db4 = cv2.imread("figures/recon_db4_manual.png")
    img_recon_db8 = cv2.imread("figures/recon_db8_manual.png")

    for name, recon in [("db4", img_recon_db4), ("db8", img_recon_db8)]:
        print(f"\n===== {name} =====")

        # 1. 整数平移搜索（确定初始中心）
        dx_int, dy_int, mse_int = brute_force_shift_int(img_orig, recon, max_shift=15)
        print(f"整数最优平移 (dx,dy) = ({dx_int}, {dy_int}), MSE = {mse_int:.2f}")

        # 2. 亚像素搜索
        dx_sub, dy_sub, mse_sub = subpixel_search_around(
            img_orig, recon, dx_int, dy_int, span=2.0, step=0.1
        )
        print(f"亚像素最优平移 (dx,dy) = ({dx_sub:.1f}, {dy_sub:.1f}), MSE = {mse_sub:.2f}")

        # 3. 用亚像素平移对齐原彩色图，计算 PSNR
        mse_full, psnr_full, aligned = align_and_evaluate(img_orig, recon, dx_sub, dy_sub)
        print(f"对齐后全图 MSE: {mse_full:.2f}, PSNR: {psnr_full:.2f} dB")

        # 4. 生成残差图并保存
        res_img = residual_image(img_orig, aligned, amplification=5.0)
        out_path = f"figures/bruteforce_subpixel_residual_{name}.png"
        cv2.imwrite(out_path, res_img)
        print(f"残差图已保存至 {out_path}")