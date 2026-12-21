import keras

print(f"Текущий бэкенд Keras: {keras.config.backend()}")

if keras.config.backend() == "tensorflow":
    import tensorflow as tf
    gpus = tf.config.list_physical_devices('GPU')
    if gpus:
        print("✅ ВИДЕОКАРТА (GPU) НАЙДЕНА И ГОТОВА К РАБОТЕ!")
        print("Детали:", gpus)
    else:
        print("❌ Видеокарта не найдена. Обучение пойдет на ПРОЦЕССОРЕ (CPU).")
        
elif keras.config.backend() == "torch":
    import torch
    if torch.cuda.is_available():
        
        print("✅ ВИДЕОКАРТА (CUDA) НАЙДЕНА И ГОТОВА К РАБОТЕ!")
        print("Модель видеокарты:", torch.cuda.get_device_name(0))
    else:
        print("❌ Видеокарта не найдена. Обучение пойдет на ПРОЦЕССОРЕ (CPU).")