"""
Tạo hình so sánh để chứng minh kết quả phân loại đúng
"""
import rasterio
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

# Đọc ảnh gốc và kết quả
with rasterio.open('data/HCM_Sentinel2_Background.tif') as src:
    # Đọc band 4,3,2 (RGB) để hiển thị
    r = src.read(3)  # B4 - Red
    g = src.read(2)  # B3 - Green  
    b = src.read(1)  # B2 - Blue
    
    # Chuẩn hóa để hiển thị
    def normalize(arr):
        arr = np.nan_to_num(arr, nan=0)
        arr = np.clip(arr, 0, 3000)
        return arr / 3000
    
    rgb = np.stack([normalize(r), normalize(g), normalize(b)], axis=-1)

with rasterio.open('output/HCM_Classified_Result.tif') as src:
    classified = src.read(1)

# Tạo colormap cho kết quả phân loại
# 0=NoData (transparent), 1=Water, 2=Urban, 3=Forest
colors = ['none', '#2c10d6', '#758b87', '#2dff44']  # NoData, Water, Urban, Forest
cmap = ListedColormap(colors)

# === HÌNH 1: SO SÁNH TỔNG QUAN ===
fig, axes = plt.subplots(1, 2, figsize=(16, 8))

axes[0].imshow(rgb)
axes[0].set_title('Ảnh vệ tinh Sentinel-2 (RGB)', fontsize=14)
axes[0].axis('off')

axes[1].imshow(classified, cmap=cmap, vmin=0, vmax=3)
axes[1].set_title('Kết quả phân loại Random Forest', fontsize=14)
axes[1].axis('off')

# Legend
legend_elements = [
    Patch(facecolor='#2c10d6', label='Water (Nước)'),
    Patch(facecolor='#758b87', label='Urban (Đô thị)'),
    Patch(facecolor='#2dff44', label='Forest (Rừng/Cây)')
]
axes[1].legend(handles=legend_elements, loc='lower right', fontsize=10)

plt.tight_layout()
plt.savefig('output/comparison_overview.png', dpi=200, bbox_inches='tight')
print("Đã lưu: output/comparison_overview.png")

# === HÌNH 2: ZOOM VÀO VÙNG SÔNG (chứng minh Water) ===
# Tìm vùng có nhiều sông - thường ở giữa ảnh
h, w = classified.shape
y1, y2 = int(h*0.3), int(h*0.6)
x1, x2 = int(w*0.4), int(w*0.7)

fig, axes = plt.subplots(1, 2, figsize=(14, 7))

axes[0].imshow(rgb[y1:y2, x1:x2])
axes[0].set_title('Ảnh gốc - Vùng sông rạch', fontsize=14)
axes[0].axis('off')

axes[1].imshow(classified[y1:y2, x1:x2], cmap=cmap, vmin=0, vmax=3)
axes[1].set_title('Phân loại - Water (xanh dương) = Sông', fontsize=14)
axes[1].axis('off')

plt.tight_layout()
plt.savefig('output/comparison_water.png', dpi=200, bbox_inches='tight')
print("Đã lưu: output/comparison_water.png")

# === HÌNH 3: ZOOM VÀO VÙNG ĐÔ THỊ ===
y1, y2 = int(h*0.5), int(h*0.75)
x1, x2 = int(w*0.3), int(w*0.55)

fig, axes = plt.subplots(1, 2, figsize=(14, 7))

axes[0].imshow(rgb[y1:y2, x1:x2])
axes[0].set_title('Ảnh gốc - Vùng đô thị', fontsize=14)
axes[0].axis('off')

axes[1].imshow(classified[y1:y2, x1:x2], cmap=cmap, vmin=0, vmax=3)
axes[1].set_title('Phân loại - Urban (xám) = Đô thị', fontsize=14)
axes[1].axis('off')

plt.tight_layout()
plt.savefig('output/comparison_urban.png', dpi=200, bbox_inches='tight')
print("Đã lưu: output/comparison_urban.png")

# === HÌNH 4: THỐNG KÊ DIỆN TÍCH ===
fig, ax = plt.subplots(figsize=(8, 6))

# Đếm pixels (bỏ NoData = 0)
water_pixels = np.sum(classified == 1)
urban_pixels = np.sum(classified == 2)
forest_pixels = np.sum(classified == 3)
total = water_pixels + urban_pixels + forest_pixels

labels = ['Water\n(Nước)', 'Urban\n(Đô thị)', 'Forest\n(Rừng/Cây)']
sizes = [water_pixels, urban_pixels, forest_pixels]
colors_pie = ['#2c10d6', '#758b87', '#2dff44']
percentages = [s/total*100 for s in sizes]

bars = ax.bar(labels, percentages, color=colors_pie, edgecolor='black')
ax.set_ylabel('Tỷ lệ (%)', fontsize=12)
ax.set_title('Thống kê diện tích lớp phủ', fontsize=14)

# Thêm số % lên bars
for bar, pct in zip(bars, percentages):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1, 
            f'{pct:.1f}%', ha='center', fontsize=12, fontweight='bold')

ax.set_ylim(0, max(percentages) + 10)

plt.tight_layout()
plt.savefig('output/area_statistics.png', dpi=200, bbox_inches='tight')
print("Đã lưu: output/area_statistics.png")

print(f"\n=== THỐNG KÊ ===")
print(f"Water:  {water_pixels:,} pixels ({water_pixels/total*100:.1f}%)")
print(f"Urban:  {urban_pixels:,} pixels ({urban_pixels/total*100:.1f}%)")
print(f"Forest: {forest_pixels:,} pixels ({forest_pixels/total*100:.1f}%)")

plt.show()
