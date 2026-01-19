import cv2
import numpy as np
import base64
import os

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("WARNING: DeepFace not found. Running in mock mode.")

class FaceRecognitionService:
    def __init__(self, faces_dir="data/faces"):
        self.faces_dir = faces_dir
        if not os.path.exists(self.faces_dir):
            os.makedirs(self.faces_dir)

    def decode_image(self, base64_string):
        # Remove header if present
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        
        encoded_data = np.frombuffer(base64.b64decode(base64_string), np.uint8)
        img = cv2.imdecode(encoded_data, cv2.IMREAD_COLOR)
        return img

    async def identify_user(self, base64_image):
        try:
            if not DEEPFACE_AVAILABLE:
                return {"status": "recognized", "user": "Guest (Vision Loading...)"}

            img = self.decode_image(base64_image)
            # Find closest match in faces_dir
            # For Phase 1, we might just detect faces first if no faces are stored
            if not os.listdir(self.faces_dir):
                return {"status": "no_faces_stored", "message": "No known users."}

            results = DeepFace.find(img_path=img, db_path=self.faces_dir, enforce_detection=False, silent=True)
            
            if len(results) > 0 and not results[0].empty:
                # Get the first match
                match_path = results[0].iloc[0]['identity']
                user_name = os.path.basename(os.path.dirname(match_path))
                return {"status": "recognized", "user": user_name}
            
            return {"status": "unknown"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def enroll_user(self, name, base64_image):
        try:
            user_dir = os.path.join(self.faces_dir, name)
            if not os.path.exists(user_dir):
                os.makedirs(user_dir)
            
            img = self.decode_image(base64_image)
            file_path = os.path.join(user_dir, f"{name}.jpg")
            cv2.imwrite(file_path, img)
            return {"status": "success", "message": f"User {name} enrolled."}
        except Exception as e:
            return {"status": "error", "message": str(e)}

face_service = FaceRecognitionService()
