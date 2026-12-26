# # """Confirm the key works and the configured model IDs exist."""
# # import os

# # from openai import OpenAI, BadRequestError

# # client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=os.environ["NVIDIA_API_KEY"])
# # llm = os.environ["LLM_MODEL"]
# # embed = os.environ["EMBED_MODEL"]

# # ids = {m.id for m in client.models.list()}
# # print("Nemotron models listed:", *sorted(i for i in ids if "nemotron" in i), sep="\n  ")
# # for model in (llm, embed):
# #     print(model, "listed" if model in ids else "NOT LISTED")

# # reply = client.chat.completions.create(
# #     model=llm, messages=[{"role": "user", "content": "Reply with the word ready."}], max_tokens=200
# # )
# # print("LLM:", reply.choices[0].message.content)
# # vec = client.embeddings.create(
# #     model=embed, input=["def get_cart(user_id): ..."], extra_body={"input_type": "passage"}
# # )
# # print("Embedding dimensions:", len(vec.data[0].embedding))


# # try:
# #     vec = client.embeddings.create(
# #         model=embed,
# #         input=["def get_cart(user_id): ..."],
# #         encoding_format="float",
# #         extra_body={"input_type": "passage", "modality": ["text"], "truncate": "END"},
# #     )
# #     print("Embedding dimensions:", len(vec.data[0].embedding))
# # except BadRequestError as e:
# #     print("Embedding failed:", e.response.text)


# import os
# from openai import OpenAI
# from dotenv import load_dotenv

# load_dotenv()

# client = OpenAI(
#     base_url="https://integrate.api.nvidia.com/v1",
#     api_key=os.environ["NVIDIA_API_KEY"]
# )

# # Test LLM
# response = client.chat.completions.create(
#     model="nvidia/nemotron-3.5-lightning-30b-a3b",
#     messages=[
#         {"role": "user", "content": "Explain knowledge graphs briefly."}
#     ],
#     max_tokens=100
# )

# print("LLM:", response.choices[0].message.content)

# # Test embeddings
# vec = client.embeddings.create(
#     model="nvidia/nemotron-3.5-embed-1b",
#     input=["Knowledge graphs represent entities and relationships."],
#     extra_body={
#         "input_type": "passage"
#     }
# )

# print("Embedding: ready")
# print("Dimensions:", len(vec.data[0].embedding))



import os
from dotenv import load_dotenv
from openai import OpenAI, APIStatusError

load_dotenv()

api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise RuntimeError("NVIDIA_API_KEY is missing")

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1/embeddings",
    api_key=api_key,
    timeout=60.0,
    max_retries=0,
)

EMBED_MODEL = "nvidia/nemotron-3.5-embed-1b"

print("Testing NVIDIA embedding endpoint...")
print("Model:", EMBED_MODEL)

try:
    result = client.embeddings.create(
        model=EMBED_MODEL,
        input=["Architecture Brain knowledge graph test"],
        extra_body={
            "input_type": "passage",
            "truncate": "END",
        },
    )

    print("\nSUCCESS")
    print("Dimensions:", len(result.data[0].embedding))
    print("First 5 values:", result.data[0].embedding[:5])

except APIStatusError as e:
    print("\nNVIDIA API REJECTED THE REQUEST")
    print("HTTP status:", e.status_code)
    print("Response body:", e.response.text)

except Exception as e:
    print("\nOTHER ERROR")
    print(type(e).__name__, str(e))
