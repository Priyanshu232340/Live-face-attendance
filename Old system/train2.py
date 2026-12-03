import cv2
import os
import numpy as np

dataset_path = "dataset"
faces = []
ids = []

for file in os.listdir(dataset_path):
    if file.lower().endswith(".jpg"):
        img = cv2.imread(f"{dataset_path}/{file}", cv2.IMREAD_GRAYSCALE)
        student_id = int(file.split(".")[1])   # User.4.1.jpg -> 4
        faces.append(img)
        ids.append(student_id)

if not faces:
    print("Dataset khali hai!")
    exit()

recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.train(faces, np.array(ids))
recognizer.save("trainer.yml")

print(f"Training complete! {len(faces)} images, {len(set(ids))} students.")