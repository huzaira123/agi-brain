from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
import base64
from app.services.face_recognition import face_service
from app.services.speech import speech_service
import os

app = FastAPI(title="AGI Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "AGI Assistant Backend is running"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    current_user = None
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            msg_type = message.get("type")
            
            if msg_type == "vision":
                image_data = message.get("image")
                # Face recognition check every few seconds or if user not identified
                if not current_user:
                    result = await face_service.identify_user(image_data)
                    if result["status"] == "recognized":
                        current_user = result["user"]
                        await websocket.send_text(json.dumps({
                            "type": "event",
                            "event": "user_identified",
                            "user": current_user,
                            "text": f"G'day {current_user}! I recognize you."
                        }))
            
            elif msg_type == "chat":
                user_text = message.get("text")
                ai_response = await speech_service.get_ai_response(user_text, user_id=current_user or "unknown")
                
                # Get TTS audio (local path for now, in future we can stream bytes)
                audio_path = await speech_service.text_to_speech(ai_response)
                
                # Read audio file and send as base64
                with open(audio_path, "rb") as f:
                    audio_base64 = base64.b64encode(f.read()).decode('utf-8')
                
                await websocket.send_text(json.dumps({
                    "type": "response",
                    "text": ai_response,
                    "audio": audio_base64
                }))
                
                # Cleanup temp file
                if os.path.exists(audio_path):
                    os.remove(audio_path)
            
            elif msg_type == "enroll":
                name = message.get("name")
                image_data = message.get("image")
                result = await face_service.enroll_user(name, image_data)
                await websocket.send_text(json.dumps({
                    "type": "event",
                    "event": "enrolled",
                    "text": result["message"]
                }))

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"Error: {e}")
        await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
