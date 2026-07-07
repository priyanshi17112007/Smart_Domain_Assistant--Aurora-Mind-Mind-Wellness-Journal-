import httpx
import sys
import re
import webbrowser  # 👈 Added for opening the browser window automatically

BASE_URL = "http://127.0.0.1:8000"

def start_client_application():
    print("========================================================")
    print("🌿      REAL-TIME MIND WELLNESS & JOURNAL SYSTEM        🌿")
    print("========================================================")
    print("🔐 GOOGLE OAUTH SECURITY PORTAL")
    print("Launching browser interface for identity verification...\n")
    
    # Automatically trigger the secure Google backend routing path
    webbrowser.open(f"{BASE_URL}/auth/login")
    
    print("👉 If the browser window did not open automatically, visit:")
    print(f"   {BASE_URL}/auth/login\n")
    
    # Capturing the authentication hash key from the local browser redirect confirmation
    session_token = input("🔑 Enter the secure verification session token displayed in your browser: ").strip()
    
    if not session_token:
        print("❌ Session token cannot be empty. Exiting.")
        return

    with httpx.Client(timeout=60.0) as client:
        try:
            # 🔄 Sending the secure session token to your newly updated auth validation layout
            auth_res = client.post(f"{BASE_URL}/auth/login", json={"session_token": session_token})
            if auth_res.status_code != 200:
                print(f"❌ Secure authentication validation rejected: {auth_res.text}")
                return
            
            auth_data = auth_res.json()
            
            # Extracting the verified configuration elements returned dynamically by Google OAuth
            email = auth_data["email"]
            name = auth_data["name"]
            
            print("\n" + "="*60)
            print(f"✅ Access Granted. Identity Context Verified: {email}")
            print(f"🔥 CURRENT LOGGED STREAK CRITERIA: {auth_data['streak_days']} DAYS")
            if auth_data['trigger_streak_alert']:
                print("🔔 [STREAK TRIGGER ACHIEVEMENT]: 7-Day Consistency Unlocked!")
            print("="*60)
            
            print(f"\n🤖 Assistant: {auth_data['proactive_greeting']}")
            print("-" * 60)

        except httpx.ConnectError:
            print("❌ Backend offline. Run 'uvicorn main:app --reload' in another tab first.")
            return

        # 🎯 ALL PREVIOUS CORRECT CONVERSATIONAL AND REPORTING LOGIC CONTINUES COMPLETELY UNTOUCHED BELOW
        while True:
            try:
                user_input = input("\n📝 You: ").strip()
                if not user_input:
                    continue
                
                if user_input.lower() in ['exit', 'quit']:
                    print("\n⏳ Recompiling secure journal analytics and data entries...")
                    report_res = client.get(f"{BASE_URL}/analytics/exit-report/{email}")
                    print(report_res.json()["report"])
                    print("\n🌿 Stay mindful. Take care!")
                    break

                print("\n🤖 Assistant: ", end="", flush=True)
                chat_payload = {"email": email, "user_input": user_input}
                
                with client.stream("POST", f"{BASE_URL}/assistant/stream", json=chat_payload) as response_stream:
                    if response_stream.status_code == 200:
                        for text_chunk in response_stream.iter_text():
                            print(text_chunk, end="", flush=True)
                        print()
                    else:
                        print(f"\n❌ Pipeline Connection Error: {response_stream.status_code}")
                print("-" * 60)

            except KeyboardInterrupt:
                print("\n🌿 Session killed safely.")
                break

if __name__ == "__main__":
    start_client_application()