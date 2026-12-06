import json
import sys

import anthropic

import crm

FIND_CONTACT = {
    "name": "find_contact",
    "description": "Looks up a Harbourleaf CRM contact by name or email.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Part of a name or an email address"},
            "limit": {"type": "integer", "description": "Most contacts to return"},
        },
        "required": ["query"],
    },
}


def find_contact(query, limit=None):
    try:
        return json.dumps(crm.search_contacts(query, limit)), False
    except crm.CrmUnreachable:
        return "Harbourleaf CRM is unreachable, try again shortly", True


def main():
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": " ".join(sys.argv[1:]) or "What's Nora's email address?"}]
    while True:
        response = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=16000,
            tools=[FIND_CONTACT],
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            break
        results = []
        for block in response.content:
            if block.type == "tool_use":
                text, is_error = find_contact(**block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": is_error})
        messages.append({"role": "user", "content": results})
    print("".join(block.text for block in response.content if block.type == "text"))


if __name__ == "__main__":
    main()
