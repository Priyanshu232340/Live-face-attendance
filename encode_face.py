import os
import pickle
import face_recognition

DATASET = "dataset_color"
encodings, ids = [], []

for folder in sorted(os.listdir(DATASET)):
    path = os.path.join(DATASET, folder)
    if not (os.path.isdir(path) and folder.isdigit()):
        continue

    good = 0
    for file in os.listdir(path):
        if not file.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        img = face_recognition.load_image_file(os.path.join(path, file))
        locs = face_recognition.face_locations(img)
        if len(locs) != 1:          # sirf wahi photo lo jisme exactly 1 face ho
            continue
        enc = face_recognition.face_encodings(img, locs)[0]
        encodings.append(enc)
        ids.append(int(folder))
        good += 1

    print(f"ID {folder}: {good} photos use hui")

if not encodings:
    print("Koi face nahi mila. Pehle capture_color.py chalao.")
    exit()

with open("encodings.pickle", "wb") as f:
    pickle.dump({"encodings": encodings, "ids": ids}, f)

print(f"Done! {len(encodings)} encodings, {len(set(ids))} students.")