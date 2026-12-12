"""Tool schemas for the named-lists plugin (what the model sees)."""

LIST_NAME = {
    "type": "string",
    "description": (
        "Name of the list (case-insensitive), e.g. 'Shopping', "
        "'Winter coat hunt', 'Books to read'."
    ),
}

SHARED = {
    "type": "boolean",
    "description": (
        "True = shared list visible to ALL Hermes profiles on this machine "
        "(e.g. a joint shopping list). False (default) = personal to this "
        "profile only."
    ),
    "default": False,
}

ITEM = {
    "description": (
        "The item to act on, identified either by its exact text "
        "(case-insensitive, e.g. 'oat milk') OR by its 1-based index as shown "
        "by lists_show (e.g. 2). Pass one or the other, not both."
    ),
}

TOOL_SCHEMAS = {
    "lists_list": {
        "name": "lists_list",
        "description": (
            "List every named list stored on disk (personal AND shared) with "
            "open/done item counts and a 'scope' field. Use this first when "
            "the user mentions lists without naming one, or when unsure which "
            "list exists — don't guess a list name into another tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    "lists_create": {
        "name": "lists_create",
        "description": (
            "Create a new named list, optionally seeded with items and a "
            "notes field. Fails if the list already exists (shared or "
            "personal). Pass shared=true for a list every profile can see."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": LIST_NAME,
                "items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional initial items, e.g. ['milk', 'eggs'].",
                },
                "notes": {
                    "type": "string",
                    "description": "Optional free-text notes, e.g. 'Saturday market run'.",
                },
                "shared": SHARED,
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    "lists_add": {
        "name": "lists_add",
        "description": (
            "Add one or more items to an existing named list. 'name' is the "
            "list's name (e.g. 'Shopping'), not a tool name — if unsure it "
            "exists, call lists_list first. Create the list with lists_create "
            "if it doesn't exist."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": LIST_NAME,
                "items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Item texts to add, e.g. ['oat milk', 'rye bread'].",
                },
            },
            "required": ["name", "items"],
            "additionalProperties": False,
        },
    },
    "lists_show": {
        "name": "lists_show",
        "description": (
            "Show the full contents of one named list: notes, every item "
            "with its index, text and done state."
        ),
        "parameters": {
            "type": "object",
            "properties": {"name": LIST_NAME},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    "lists_done": {
        "name": "lists_done",
        "description": (
            "Mark an item done (or not done) on a list. Typical for shopping "
            "lists: 'mark the milk as done'. Use lists_show first if unsure "
            "of the item's exact text or index."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": LIST_NAME,
                "item": ITEM,
                "done": {
                    "type": "boolean",
                    "description": "True = done (default), false = un-done it again.",
                    "default": True,
                },
            },
            "required": ["name", "item"],
            "additionalProperties": False,
        },
    },
    "lists_remove": {
        "name": "lists_remove",
        "description": "Remove a single item from a named list.",
        "parameters": {
            "type": "object",
            "properties": {"name": LIST_NAME, "item": ITEM},
            "required": ["name", "item"],
            "additionalProperties": False,
        },
    },
    "lists_delete": {
        "name": "lists_delete",
        "description": "Delete an entire named list and all its items. Irreversible.",
        "parameters": {
            "type": "object",
            "properties": {"name": LIST_NAME},
            "required": ["name"],
            "additionalProperties": False,
        },
    },
}
