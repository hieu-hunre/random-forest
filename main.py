import pandas as pd
import numpy as np
import rasterio
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
import warnings

# Tắt warning spam khi predict
warnings.filterwarnings('ignore', category=UserWarning)

# LABELS: Water=1, Urban=2, Forest=3

# 1. ĐỌC DỮ LIỆU HUẤN LUYỆN
df = pd.read_csv('data/Training_Data_150_Points.csv')
bands = ['B2', 'B3', 'B4', 'B8', 'B11', 'B12']

X = df[bands]
y = df['label']

# Chia dữ liệu 70/30 để kiểm tra overfitting
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

# 2. HUẤN LUYỆN MODEL RANDOM FOREST (có regularization để giảm overfitting)
print("Đang huấn luyện mô hình...")
rf = RandomForestClassifier(
    n_estimators=150,
    max_depth=10,           # Giới hạn độ sâu cây để tránh overfitting
    min_samples_leaf=3,     # Mỗi lá cần ít nhất 3 samples
    random_state=42
)
rf.fit(X_train, y_train)

# --- KIỂM TRA OVERFITTING ---
train_acc = accuracy_score(y_train, rf.predict(X_train))
test_acc = accuracy_score(y_test, rf.predict(X_test))
print(f"\n=== KIỂM TRA OVERFITTING ===")
print(f"Training Accuracy: {train_acc:.4f}")
print(f"Test Accuracy:     {test_acc:.4f}")
print(f"Chênh lệch:        {train_acc - test_acc:.4f}")

if train_acc - test_acc > 0.1:
    print("⚠️  CẢNH BÁO: Có dấu hiệu OVERFITTING (chênh lệch > 10%)")
elif train_acc == 1.0:
    print("⚠️  CẢNH BÁO: Training Accuracy = 100% - Model có thể đã học thuộc dữ liệu")
else:
    print("✅ Model có vẻ ổn định")

# Cross-validation để đánh giá chính xác hơn
cv_scores = cross_val_score(rf, X, y, cv=5)
print(f"\n5-Fold Cross-Validation: {cv_scores.mean():.4f} (+/- {cv_scores.std()*2:.4f})")
print(f"Chi tiết từng fold: {[f'{s:.4f}' for s in cv_scores]}")

# Classification Report chi tiết
y_pred = rf.predict(X_test)
print(f"\n=== CLASSIFICATION REPORT ===")
print(classification_report(y_test, y_pred, target_names=['Water(1)', 'Urban(2)', 'Forest(3)']))

# 3. ĐỌC FILE ẢNH VỆ TINH VÀ PHÂN LOẠI (INFERENCE)
input_tif = 'data/HCM_Sentinel2_Background.tif'
output_tif = 'output/HCM_Classified_Result.tif'

with rasterio.open(input_tif) as src:
    # Đọc tất cả các band ảnh
    img_data = src.read().astype('float32')
    profile = src.profile # Lưu lại thông số tọa độ của file gốc
    nodata_value = src.nodata  # Lấy giá trị NoData từ file gốc
    
    # Reshape dữ liệu ảnh để đưa vào model (C x H x W -> (H*W) x C)
    c, h, w = img_data.shape
    img_2d = img_data.reshape(c, h * w).T
    
    # Tạo mask cho vùng có dữ liệu (không phải NoData/NaN/background)
    # GEE export thường có NaN ở vùng ngoài
    valid_mask = ~np.any(np.isnan(img_2d), axis=1)  # Loại bỏ pixel có NaN
    valid_mask &= ~np.all(img_2d == 0, axis=1)      # Loại bỏ pixel có tất cả bands = 0
    
    valid_pixels = np.sum(valid_mask)
    print(f"Đang phân loại ảnh ({h}x{w})...")
    print(f"  Tổng pixels: {h*w:,} | Pixels hợp lệ: {valid_pixels:,} | NoData: {h*w - valid_pixels:,}")
    
    # Khởi tạo kết quả với giá trị 0 (NoData)
    result_1d = np.zeros(img_2d.shape[0], dtype='uint8')
    
    # Chỉ predict trên pixels hợp lệ
    valid_data = img_2d[valid_mask]
    
    batch_size = 100000
    n_valid = valid_data.shape[0]
    valid_results = np.zeros(n_valid, dtype='uint8')
    
    for i in range(0, n_valid, batch_size):
        end = min(i + batch_size, n_valid)
        valid_results[i:end] = rf.predict(valid_data[i:end])
        progress = (end / n_valid) * 100
        print(f"  Tiến trình: {progress:.1f}%", end='\r')
    
    # Gán kết quả vào đúng vị trí
    result_1d[valid_mask] = valid_results
    
    print(f"\n  Hoàn thành phân loại!")
    
    # Reshape kết quả về dạng ảnh 2D
    result_2d = result_1d.reshape(h, w).astype('uint8')

# 4. XUẤT FILE KẾT QUẢ CÓ TỌA ĐỘ
profile.update(dtype=rasterio.uint8, count=1, nodata=0)  # Đặt NoData = 0
with rasterio.open(output_tif, 'w', **profile) as dst:
    dst.write(result_2d, 1)

print(f"Hoàn thành! Kết quả đã lưu tại: {output_tif}")

# 5. VẼ MA TRẬN NHẦM LẪN (Dùng cho Slide)
plt.figure(figsize=(8, 6))
sns.heatmap(confusion_matrix(y_test, y_pred), annot=True, fmt='d', cmap='Blues')
plt.title('Confusion Matrix - Local RF Model')
plt.xlabel('Predicted')
plt.ylabel('Actual')
plt.savefig('output/confusion_matrix.png', dpi=150, bbox_inches='tight')  # Lưu file thay vì show
print("Đã lưu biểu đồ: output/confusion_matrix.png")
plt.show()