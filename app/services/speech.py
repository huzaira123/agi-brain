import edge_tts
import asyncio
import os
from groq import Groq
from dotenv import load_dotenv
from app.services.memory import memory_service
from app.services.actions import action_service

load_dotenv()

class SpeechService:
    def __init__(self):
        # We will use Frontend STT (Web Speech API) to avoid installing PyTorch/Whisper locally.
        self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    async def text_to_speech(self, text, voice="en-US-AvaNeural"):
        communicate = edge_tts.Communicate(text, voice)
        # In a real app, we'd stream this. For now, save to temp and send base64 or path.
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            await communicate.save(tmp_file.name)
            return tmp_file.name

    async def speech_to_text(self, audio_path):
        # STT is now handled on the frontend for zero-dependency speed.
        return "Audio processing disabled in Lite Mode."

    async def get_ai_response(self, user_input, user_id="anonymous", history=[]):
        # Retrieve relevant memories
        memories = await memory_service.retrieve_memories(user_id, user_input)
        memory_context = "\n".join(memories) if memories else "No previous history."

        system_prompt = f"""
        You are 'Vision', an advanced AGI Assistant. 
        You can see the user and perform actions in their browser.
        
        USER CONTEXT: {memory_context}

        INSTRUCTIONS:
        1. If user asks to open a site (WhatsApp, YouTube, etc.), start your response with '[ACTION]' followed by the task.
        2. Be proactive. If you see something in memory, use it.
        3. Be natural and friendly.
        """

        chat_completion = self.groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                *history,
                {"role": "user", "content": user_input}
            ],
            model="llama3-70b-8192", # Higher model for better reasoning
        )
        
        response_text = chat_completion.choices[0].message.content
        
        # Check for actions
        if "[ACTION]" in response_text:
            action_parts = response_text.split("[ACTION]")
            action_desc = action_parts[1].split("\n")[0].strip()
            action_result = await action_service.perform_task(action_desc)
            response_text = action_parts[0] + f"\n(Handled: {action_result})"

        # Store in memory
        await memory_service.store_memory(user_id, user_input, {"role": "user"})
        await memory_service.store_memory(user_id, response_text, {"role": "assistant"})

        return response_text

speech_service = SpeechService()
