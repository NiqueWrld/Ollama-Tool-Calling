
from Core.ollama_client import OllamaClient
from Agents.Management.ProjectManager import ProjectManager


def main():

    # Initialise Ollama
    client = OllamaClient(
        model="qwen2.5-coder:latest"
    )

    # Check Ollama connection
    if not client.is_connected():
        print("Error: Cannot connect to Ollama.")
        return

    # Initialise Project Manager
    project_manager = ProjectManager(client)

    print("=" * 50)
    print("       AI SOFTWARE DEVELOPMENT ORGANISATION")
    print("=" * 50)
    print("Project Manager is ready.")
    print("Type 'exit' to end the conversation.")
    print("-" * 50)

    # Conversation history
    messages = [
        {
            "role": "system",
            "content": project_manager.system_instruction()
        }
    ]

    while True:

        try:
            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit"]:
                print("\nProject Manager: Goodbye!")
                break

            # Add user message
            messages.append({
                "role": "user",
                "content": user_input
            })

            # Communicate with Project Manager
            response = client.chat_with_messages(
                messages=messages
            )

            if "error" in response:
                print(f"\nError: {response['error']}")
                messages.pop()
                continue

            assistant_message = response["message"]["content"]

            # Save assistant response
            messages.append({
                "role": "assistant",
                "content": assistant_message
            })

            print(f"\nProject Manager: {assistant_message}")

        except KeyboardInterrupt:
            print("\n\nExiting...")
            break


if __name__ == "__main__":
    main()
