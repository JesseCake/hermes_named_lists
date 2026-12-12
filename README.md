# named-lists

Persistent named lists for Hermes Agent — shopping lists, hunting lists,
wishlists, or anything flexible.

## Scope: personal vs shared

- **Personal** (default): `$HERMES_HOME/lists/lists.json` — visible only
  to this profile.
- **Shared** (`shared=true` on `lists_create`): `<shared-root>/shared-lists/lists.json`
  where shared-root is the nearest ancestor of the profile home containing a
  `profiles/` dir (override with `HERMES_SHARED_LISTS_DIR`). Every profile
  on this machine sees shared lists; add/mark-done/remove apply for everyone.

A name may exist in only one store — `lists_create` refuses collisions
across both, and `lists_list` / every result carries a `scope` field.

## Tools

| Tool | Purpose |
| --- | --- |
| `lists_list` | All lists (personal + shared) with open/done counts |
| `lists_create` | Create a list (optional seed items, notes, `shared`) |
| `lists_add` | Add items |
| `lists_show` | Full contents incl. item indices |
| `lists_done` | Mark an item done / un-done |
| `lists_remove` | Remove one item |
| `lists_delete` | Delete the whole list |

List names are case-insensitive. Items can be referenced by exact text or
by the 1-based index shown in `lists_show`.

## Enable (per profile)

```bash
hermes plugins enable named-lists --no-allow-tool-override
```

Run this in each profile you want it in. Restart the gateway / desktop app
afterwards so the tools are registered.
