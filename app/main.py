import argparse
import os
import sys
import json

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def execute_tool(tool_call):
    if tool_call.function.name == "Read":
        args_dict = json.loads(tool_call.function.arguments)
        file_path = args_dict['file_path']
        with open(file_path,"r+") as f:
            file_content = f.read()
            return file_content

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages = []
    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=[{"role": "user", "content": args.p}],
            tools=[{
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                    }
                }
                }
            ]
        )
        messages.append(chat.choices[0].message)
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        for chosen in chat.choices:
            if chosen.message.tool_calls:
                for tool_call in chosen.message.tool_calls:
                    result = execute_tool(tool_call)
                    messages.append({
                        role: "tool",
                        tool_call_id: tool_call.id,
                        content: result
                    })
            else:
                # raise RuntimeError("no tool calls in response")
                print(chat.choices[0].message.content)
                break
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    # print("Logs from your program will appear here!", file=sys.stderr)

if __name__ == "__main__":
    main()
