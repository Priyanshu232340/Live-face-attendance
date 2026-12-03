import cv2
import os

student_id = input("enter student id(only num):")

dataset_path = "dataset"
os.makedirs(dataset_path,exist_ok=True)

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
camera = cv2.VideoCapture(0)
count = 0

while True:
    success,frame = camera.read()
    if not success:
        print("camera not found")
        break
    gray = cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    faces = face_detector.detectMultiScale(
        gray,scaleFactor= 1.1, minNeighbors=5,minSize=(100,100)
    )

    if len(faces) ==1:
        x,y,w,h = faces[0]
        count +=1

        face = cv2.resize(gray[y:y+h,x:x+w],(200,200))
        cv2.imwrite(f"{dataset_path}/User.{student_id}.{count}.jpg",face)

        cv2.rectangle(frame,(x,y),(x+w,y+h),(0,255,0),2)
        cv2.putText(frame,f"Images:{count}/30",(x,y-10),
                    cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)
    elif len(faces)>1:
        cv2.putText(frame,"only 1 face required",(20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,0.8, (0,0,255),2)

    cv2.imshow("face Registration - Press Q to stop",frame)

    key = cv2.waitKey(100) & 0xFF
    if key == ord("q") or count >= 30:
        break

camera.release()
cv2.destroyAllWindows()
print("Registration complete! {count} image saved.")
