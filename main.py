import os
import argparse
import json
import socket
from urllib.parse import urlparse
from local import *
from functions.get_files_info import *
from call_function import call_function
from config import system_prompt
from call_function import available_functions
from dotenv import load_dotenv
from openai import OpenAI

#load_dotenv()
#api_key = os.environ.get("OPENROUTER_API_KEY")
#if api_key is None:
#    raise RuntimeError("No API key found.")
context = 0

# Checks the server is available to use instead of just running locally on the laptop
def check_server():
    url = urlparse(SERVER)
    host = url.hostname
    port = url.port or 11434
    try:
        # Test whether a socket can be created by 
        with socket.create_connection((host, port), timeout=10.0) as sock:
            print("Server online, using home cloud")
            context = SERVERCONTEXT
            return SERVER
    # Fallback to local instance if the server isn't accessible
    except (socket.timeout, ConnectionRefusedError, socket.gaierror) as e:
        print(f"Server unavailable ({e}), falling back to local inference")
        context = LOCALCONTEXT
        return LOCAL

client = OpenAI(
    base_url=check_server(),
    api_key="LocallyHosted",
)

# Get if verbose, maybe
parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("project", nargs='?', type=str, help="Project directory")
parser.add_argument("user_prompt", nargs='?', type=str, help="User prompt")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()

def call_AI(messages, num: int):
    if num == 19:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=available_functions,
            #temperature=0.3,
            tool_choice="none",
            #stream=True
            num_ctx=context,
        )
    else:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=available_functions,
            num_ctx=context,
            #temperature=0.3,
            #stream=True,
            #stream_options={
            #    include_usage=True
            #}
        )
    if response.usage.prompt_tokens is None or response.usage.completion_tokens is None:
        raise RuntimeError("Possibly incomplete response.")
    else:
        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
    return response

def agent_loop(messages, project, user_prompt, verbose):
    for i in range(0,20):
        print(i+1)
        response = call_AI(messages, i)
        message = response.choices[0].message
        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
        messages.append(message)
        if message.tool_calls != None:
            for tool_call in message.tool_calls:
                function_args = json.loads(tool_call.function.arguments or "{}")
                result = call_function(tool_call, verbose, project)
                messages.append(result)
                if result["content"] == None or "":
                    raise Exception("Error: No tool content")
                if args.verbose == True:
                    print(f'-> {result["content"]}')
                print(f"Calling function: {tool_call.function.name}({function_args})")
        else:
            #messages.append(message)
            if verbose==True:
                print(f"User prompt: {user_prompt}")
                print(f"Model: {response.model}")
                print(f"Prompt tokens: {prompt_tokens}")
                print(f"Response tokens: {completion_tokens}")
            print(message.content)
            new_prompt = input("Any other questions?\n")
            if new_prompt.lower() == "exit" or new_prompt.lower() == "quit":
                return 0
            else: 
                message = {"role": "user", "content": new_prompt}
                messages.append(message)
                status = agent_loop(messages, project, new_prompt, verbose)
                return status
#        if i == 19:
#            print(f"Out of calls")
#            return 1
#        else: 
#            return 0

def main():
    if args.project == None:
        args.project = input("What project would you like to work on?\n")
    if args.user_prompt == None:
        args.user_prompt = input("What would you like help with?\n")
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user","content": args.user_prompt},
    ]
    
    status = agent_loop(messages, args.project, args.user_prompt, args.verbose)
    return status


if __name__ == "__main__":
    main()
