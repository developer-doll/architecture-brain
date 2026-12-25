"""Confirm the key works and the configured model IDs exist."""
import os

from openai import OpenAI

client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=os.environ["NVIDIA_API_KEY"])
llm = os.environ["LLM_MODEL"]
embed = os.environ["EMBED_MODEL"]

ids = {m.id for m in client.models.list()}
print("Nemotron models listed:", *sorted(i for i in ids if "nemotron" in i), sep="\n  ")
for model in (llm, embed):
    print(model, "listed" if model in ids else "NOT LISTED")

reply = client.chat.completions.create(
    model=llm, messages=[{"role": "user", "content": "Reply with the word ready."}], max_tokens=200
)
print("LLM:", reply.choices[0].message.content)
vec = client.embeddings.create(
    model=embed, input=["def get_cart(user_id): ..."], extra_body={"input_type": "passage"}
)
print("Embedding dimensions:", len(vec.data[0].embedding))
