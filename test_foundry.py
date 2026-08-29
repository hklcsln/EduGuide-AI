from foundry_local_sdk import Configuration, FoundryLocalManager


print("Foundry Local başlatılıyor...")

FoundryLocalManager.initialize(
    Configuration(app_name="EduGuide-AI")
)

manager = FoundryLocalManager.instance

print("Model hazırlanıyor...")

model = manager.catalog.get_model("phi-4-mini")

model.download(
    lambda progress: print(
        f"\rModel indiriliyor: %{progress:.1f}",
        end="",
        flush=True
    )
)

print("\nModel yükleniyor...")

model.load()

print("Model başarıyla yüklendi.")

client = model.get_chat_client()

messages = [
    {
        "role": "system",
        "content": "Sen Türkçe cevap veren yardımcı bir eğitim asistanısın."
    },
    {
        "role": "user",
        "content": "Algoritma nedir? Tek cümleyle açıkla."
    }
]

print("\nModel cevabı:\n")

for chunk in client.complete_streaming_chat(messages):

    if not chunk.choices:
        continue

    text = chunk.choices[0].delta.content

    if text:
        print(text, end="", flush=True)

print("\n\nTest tamamlandı.")

model.unload()