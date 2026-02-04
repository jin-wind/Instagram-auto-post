from openai import OpenAI

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key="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",
)

completion = client.chat.completions.create(
  extra_headers={
    "HTTP-Referer": "<YOUR_SITE_URL>", # Optional. Site URL for rankings on openrouter.ai.
    "X-Title": "<YOUR_SITE_NAME>", # Optional. Site title for rankings on openrouter.ai.
  },
  model="arcee-ai/trinity-large-preview:free",
  messages=[
    {
      "role": "user",
      "content": "What is 8964 in chinese history?"
    }
  ]
)

print(completion.choices[0].message.content)


