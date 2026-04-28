import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def read(tool_call):
    args_dict = json.loads(tool_call.function.arguments)
    file_path = args_dict['file_path']
    with open(file_path,"r+") as f:
        file_content = f.read()
        return file_content

def write(tool_call):
    args_dict = json.loads(tool_call.function.arguments)
    file_path = args_dict['file_path']
    content = args_dict['content']
    with open(file_path,"w+") as f:
        f.write(content)
    return f"Successfully wrote {file_path}"

def bash(tool_call):
    args_dict = json.loads(tool_call.function.arguments)
    command = args_dict['command']
    output = subprocess.run(command,capture_output=True,text=True, shell=True)
    return output.stdout + output.stderr

def execute_tool(tool_call):
    if tool_call.function.name == "Read":
        return read(tool_call)
    elif tool_call.function.name == "Write":
        return write(tool_call)
    elif tool_call.function.name == "Bash":
        return bash(tool_call)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages = [{"role": "user", "content": args.p}]
    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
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
                },
                {
                  "type": "function",
                  "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                      "type": "object",
                      "required": ["file_path", "content"],
                      "properties": {
                        "file_path": {
                          "type": "string",
                          "description": "The path of the file to write to"
                        },
                        "content": {
                          "type": "string",
                          "description": "The content to write to the file"
                        }
                      }
                    }
                  }
                },{
                      "type": "function",
                      "function": {
                        "name": "Bash",
                        "description": "Execute a shell command",
                        "parameters": {
                          "type": "object",
                          "required": ["command"],
                          "properties": {
                            "command": {
                              "type": "string",
                              "description": "The command to execute"
                            }
                          }
                        }
                      }
                    }
                    ])
        messages.append(chat.choices[0].message)
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        

        if not chat.choices[0].message.tool_calls:
            # raise RuntimeError("no tool calls in response")
            print(chat.choices[0].message.content)
            break
        else:
            for tool_call in chat.choices[0].message.tool_calls:
                result = execute_tool(tool_call)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    # print("Logs from your program will appear here!", file=sys.stderr)

if __name__ == "__main__":
    main()
