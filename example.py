import os
import numpy as np
import keras
from keras import layers
import tensorflow as tf
import matplotlib.pyplot as plt

# 1. ВАШ РЕАЛЬНЫЙ ПУТЬ (буква 'r' перед строкой обязательна для Windows!)
dataset_path = r"C:/Users/andre/PY/Images/kagglecatsanddogs_5340/PetImages"

print(f"Проверка пути: {os.path.exists(dataset_path)}")
if not os.path.exists(dataset_path):
    raise FileNotFoundError(f"Папка не найдена: {dataset_path}")

# 2. Фильтрация битых изображений
num_skipped = 0
for folder_name in ("Cat", "Dog"):
    folder_path = os.path.join(dataset_path, folder_name)
    for fname in os.listdir(folder_path):
        fpath = os.path.join(folder_path, fname)
        try:
            with open(fpath, "rb") as fobj:
                is_jfif = b"JFIF" in fobj.peek(10)
        except Exception:
            is_jfif = False

        if not is_jfif:
            num_skipped += 1
            os.remove(fpath)

print(f"✅ Удалено битых изображений: {num_skipped}")

# 3. Генерация Dataset
image_size = (180, 180)
batch_size = 32  # Уменьшено с 128 до 32 для стабильной работы на домашней GPU

print("Загрузка датасета (это может занять 10-30 секунд)...")
train_ds, val_ds = keras.utils.image_dataset_from_directory(
    dataset_path,
    validation_split=0.2,
    subset="both",
    seed=1337,
    image_size=image_size,
    batch_size=batch_size,
)

# 4. Аугментация данных
data_augmentation_layers = [
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.1),
]

def data_augmentation(images):
    for layer in data_augmentation_layers:
        images = layer(images)
    return images

# Применяем аугментацию и prefetching для ускорения
train_ds = train_ds.map(
    lambda img, label: (data_augmentation(img), label),
    num_parallel_calls=tf.data.AUTOTUNE,  # <-- Изменено здесь
)
# Prefetching samples in GPU memory helps maximize GPU utilization.
train_ds = train_ds.prefetch(tf.data.AUTOTUNE)  # <-- Изменено здесь
val_ds = val_ds.prefetch(tf.data.AUTOTUNE)  # <-- Изменено здесь

# 5. Построение модели (упрощенный Xception)
def make_model(input_shape, num_classes):
    inputs = keras.Input(shape=input_shape)
    x = layers.Rescaling(1.0 / 255)(inputs)
    x = layers.Conv2D(128, 3, strides=2, padding="same")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("relu")(x)

    previous_block_activation = x
    for size in [256, 512, 728]:
        x = layers.Activation("relu")(x)
        x = layers.SeparableConv2D(size, 3, padding="same")(x)
        x = layers.BatchNormalization()(x)
        x = layers.Activation("relu")(x)
        x = layers.SeparableConv2D(size, 3, padding="same")(x)
        x = layers.BatchNormalization()(x)
        x = layers.MaxPooling2D(3, strides=2, padding="same")(x)

        residual = layers.Conv2D(size, 1, strides=2, padding="same")(previous_block_activation)
        x = layers.add([x, residual])
        previous_block_activation = x

    x = layers.SeparableConv2D(1024, 3, padding="same")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("relu")(x)
    x = layers.GlobalAveragePooling2D()(x)
    
    units = 1 if num_classes == 2 else num_classes
    x = layers.Dropout(0.25)(x)
    outputs = layers.Dense(units, activation=None)(x)
    
    return keras.Model(inputs, outputs)

model = make_model(input_shape=image_size + (3,), num_classes=2)
model.summary() # Покажет структуру модели вместо графика, что удобнее в консоли

# 6. Компиляция и обучение
epochs = 10 # Для теста хватит 10 эпох, в оригинале было 25

callbacks = [
    keras.callbacks.ModelCheckpoint("save_at_{epoch}.keras"),
]

model.compile(
    optimizer=keras.optimizers.Adam(3e-4),
    loss=keras.losses.BinaryCrossentropy(from_logits=True),
    metrics=[keras.metrics.BinaryAccuracy(name="acc")],
)

print("🚀 Начинаем обучение...")
model.fit(
    train_ds,
    epochs=epochs,
    callbacks=callbacks,
    validation_data=val_ds,
)

# 7. Проверка на новых данных (умный поиск первой попавшейся картинки кота)
cat_folder = os.path.join(dataset_path, "Cat")
# Берем первый файл из папки Cat, который заканчивается на .jpg
sample_image_name = next(f for f in os.listdir(cat_folder) if f.lower().endswith('.jpg'))
sample_image_path = os.path.join(cat_folder, sample_image_name)

print(f"/n🔍 Тестируем модель на изображении: {sample_image_name}")
img = keras.utils.load_img(sample_image_path, target_size=image_size)
plt.imshow(img)
plt.axis("off")
plt.show()

img_array = keras.utils.img_to_array(img)
img_array = keras.ops.expand_dims(img_array, 0)  # Создаем размерность батча

predictions = model.predict(img_array)
score = float(keras.ops.sigmoid(predictions[0][0]))

print(f"Результат: Это кот с вероятностью {100 * (1 - score):.2f}% и собака с вероятностью {100 * score:.2f}%")