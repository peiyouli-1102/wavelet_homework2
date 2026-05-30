import numpy as np
import cv2

def find_shift_bruteforce(original, reconstructed, max_shift=15):
    """
    暴力搜索整数平移量 (dx, dy)，使得 np.roll(recon, shift) 与原图的 MSE 最小。
    搜索范围：dx, dy ∈ [-max_shift, max_shift]。
    返回最佳整数平移 (dx, dy) 和对应的最小 MSE。
    """
    best_shift = (0, 0)
    best_mse = float('inf')

    # 转换为灰度以加速计算（色彩通道平移量相同）
    if len(original.shape) == 3:
        orig = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY).astype(np.float64)
        recon = cv2.cvtColor(reconstructed, cv2.COLOR_BGR2GRAY).astype(np.float64)
    else:
        orig = original.astype(np.float64)
        recon = reconstructed.astype(np.float64)

    for dx in range(-max_shift, max_shift + 1):
        for dy in range(-max_shift, max_shift + 1):
            # 将重构图像循环平移 (dy, dx)，np.roll 的 axis: 0=行, 1=列
            aligned = np.roll(recon, (dy, dx), axis=(0, 1))
            mse = np.mean((orig - aligned) ** 2)
            if mse < best_mse:
                best_mse = mse
                best_shift = (dx, dy)
    return best_shift, best_mse

def align_and_evaluate(original, reconstructed, shift):
    """对齐全图并计算全图 PSNR / MSE（彩色或灰度均可）"""
    dx, dy = shift
    # 循环平移
    aligned = np.roll(reconstructed, (dy, dx), axis=(0, 1))
    diff = original.astype(np.float64) - aligned.astype(np.float64)
    mse = np.mean(diff ** 2)
    if mse == 0:
        psnr = float('inf')
    else:
        psnr = 10 * np.log10(255.0 ** 2 / mse)
    return mse, psnr

if __name__ == "__main__":
    img_orig = cv2.imread("figures/kodim01.png")
    img_recon_db4 = cv2.imread("figures/recon_db4_manual.png")
    img_recon_db8 = cv2.imread("figures/recon_db8_manual.png")

    print("=== 暴力搜索整数平移量 ===")
    for name, recon in [("db4", img_recon_db4), ("db8", img_recon_db8)]:
        shift, best_mse = find_shift_bruteforce(img_orig, recon, max_shift=15)
        mse, psnr = align_and_evaluate(img_orig, recon, shift)
        print(f"{name} 估计偏移 (dx, dy) = {shift}")
        print(f"对齐后全图 MSE: {mse:.2f}, PSNR: {psnr:.2f} dB\n")