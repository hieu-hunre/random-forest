import rasterio

src = rasterio.open(r'data/HCM_Sentinel2_Background.tif')
print('So bands:', src.count)