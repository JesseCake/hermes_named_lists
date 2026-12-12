"""named-lists — persistent named lists (shopping, hunting, wishlists, ...)
exposed as agent tools.

Storage: $HERMES_HOME/lists/lists.json (profile-safe via get_hermes_home()).
"""

import json

from . import store
from .schemas import TOOL_SCHEMAS


def _ok(payload: dict) -> str:
    return json.dumps({"success": True, **payload}, ensure_ascii=False)


def _err(message: str) -> str:
    return json.dumps({"success": False, "error": message}, ensure_ascii=False)


def _make(fn):
    def handle(params, **kwargs):
        del kwargs  # task_id etc. — not used
        try:
            return _ok(fn(**params))
        except TypeError as exc:
            return _err(f"Bad arguments: {exc}")
        except store.ListError as exc:
            return _err(str(exc))

    return handle


def register(ctx):
    handlers = {
        "lists_list": _make(lambda: {"lists": store.list_summaries()}),
        "lists_create": _make(
            lambda name, items=None, notes="", shared=False: store.create_list(
                name, items=items, notes=notes, shared=shared
            )
        ),
        "lists_add": _make(
            lambda name, items: store.add_items(name, items)
        ),
        "lists_show": _make(lambda name: store.show_list(name)),
        "lists_done": _make(
            lambda name, item, done=True: store.set_done(name, item, done=done)
        ),
        "lists_remove": _make(lambda name, item: store.remove_item(name, item)),
        "lists_delete": _make(lambda name: store.delete_list(name)),
    }
    for tool_name, schema in TOOL_SCHEMAS.items():
        ctx.register_tool(
            name=tool_name,
            toolset="named_lists",
            schema=schema,
            handler=handlers[tool_name],
        )


__all__ = ["register"]
