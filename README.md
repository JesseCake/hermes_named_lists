# Named lists for Hermes

Lists for [Hermes Agent](https://github.com/NousResearch/hermes-agent): the shopping list, things to
pack, books to read, a wishlist, anything. Ask the agent to start a list, add to it, tick things off
and read it back. A list can be **personal** to one agent, or **shared** by every agent on the
machine, like a household shopping list that both the kitchen speaker and your phone can add to.

> "Start a shared shopping list with oat milk and rye bread."
>
> "Add eggs and coffee to the shopping."
>
> "What's on the shopping list?"
>
> "Tick off the oat milk."
>
> "Make me a list of clothes I want to buy: a chunky dark jumper."

## Where this comes from

[Supernova](https://github.com/JesseCake/supernova) was a home-grown household voice assistant with
a shared shopping list among its tools. [Hermes Agent](https://github.com/NousResearch/hermes-agent)
now does the agent part far better than one person's project could, so Supernova's household
features are being ported to Hermes as plugins, alongside
[the speakers](https://github.com/JesseCake/hermes_supernova_speaker_plugin),
[memory](https://github.com/JesseCake/hermes_supernova_memory),
[recipes](https://github.com/JesseCake/hermes_recipes) and
[train times](https://github.com/JesseCake/hermes_ptv_melbourne). This plugin generalises the
shopping list into any number of named lists.

## Install

No dependencies and no settings. Hermes keeps each agent (profile) separate: the default agent lives
in `~/.hermes`, a named one such as `voice` in `~/.hermes/profiles/voice`. Link the plugin into each
agent that should have lists.

```bash
git clone https://github.com/JesseCake/hermes_named_lists ~/hermes_named_lists

# default agent
mkdir -p ~/.hermes/plugins
ln -s ~/hermes_named_lists ~/.hermes/plugins/named-lists
hermes plugins enable named-lists

# a named agent, e.g. "voice"
mkdir -p ~/.hermes/profiles/voice/plugins
ln -s ~/hermes_named_lists ~/.hermes/profiles/voice/plugins/named-lists
hermes -p voice plugins enable named-lists

hermes gateway restart          # if you run the gateway, so it loads the tools
```

Use `~` or a full path in the link: a relative one is resolved from inside `plugins/` and breaks.
Every link points at the same folder, so updating is `cd ~/hermes_named_lists && git pull` and a
gateway restart.

If you've trimmed an agent's tools, turn the toolset on for the platform you use:
`hermes -p voice tools enable named_lists --platform supernova_satellite` (or `telegram`, and so on).

## Personal and shared lists

| | Personal (the default) | Shared |
| --- | --- | --- |
| Made with | "make a list of ..." | "make a **shared** list of ..." (`shared=true`) |
| Who sees it | Only the agent it was made in | Every agent on the machine |
| Stored in | `<agent's folder>/lists/lists.json` | `~/.hermes/shared-lists/lists.json` |

Once a list exists, adding, ticking off and removing work the same for both, and every answer says
which kind the list is. A name can only be used once among the lists an agent can see, so
"Shopping" is never ambiguous.

"Personal" means personal to an **agent**, not to a person. If several people talk to the same agent
(for example everyone using the kitchen speakers), they share that agent's personal lists. Give
each person their own Hermes agent for truly private lists, and use shared lists for the household.

## The tools

| Tool | What it does |
| --- | --- |
| `lists_list` | Every list this agent can see, with how many items are open and done |
| `lists_create` | Start a list, optionally with first items, a note ("Saturday market run") and `shared` |
| `lists_add` | Add one or more items |
| `lists_show` | Everything on a list: each item's number, text and whether it's done |
| `lists_done` | Tick an item off (or un-tick it) |
| `lists_remove` | Take an item off the list |
| `lists_delete` | Delete a whole list |

List names are matched ignoring case, spaces and punctuation ("shopping", "Shopping!"). An item is
named by its text (any case, but otherwise exact: "oat milk") or by its number from `lists_show`.

Ticking off keeps the item on the list, marked done with the time, which suits shopping: you can see
what's been bought. Removing takes it off entirely.

## How it works

- **Plain JSON** you can read, back up or edit by hand:

  ```json
  {"version": 1, "lists": {
    "shopping": {"name": "Shopping", "notes": "", "created": "...", "updated": "...", "next_id": 3,
      "items": [{"id": 1, "text": "oat milk", "done": true, "added": "...", "done_at": "..."},
                {"id": 2, "text": "rye bread", "done": false, "added": "...", "done_at": null}]}}}
  ```

- **Where the shared file is.** The plugin finds the Hermes folder that holds `profiles/`
  (normally `~/.hermes`), so every agent reaches the same shared file. Set `HERMES_SHARED_LISTS_DIR`
  in the agents' environment to keep shared lists somewhere else.
- **Safe with several agents at once.** Every change takes a lock on the file, re-reads it, and
  writes a new copy that replaces the old one in a single step, so two agents adding to the shopping
  list at the same moment can't lose each other's items or leave a half-written file.
- **Errors are written for the model.** Asking for a list that doesn't exist answers with the lists
  that do, so the agent can correct itself.

## Troubleshooting

| You see | Fix |
| --- | --- |
| The agent doesn't seem to have list tools | `hermes plugins list` (with `-p <agent>`) should show `named-lists` enabled; restart the gateway after enabling. If you've trimmed tools, enable the `named_lists` toolset for your platform |
| A list made in one agent is missing in another | It's personal. Make it shared (create it again with `shared`, or move it between the files by hand) |
| "List '...' already exists" | Names are unique among the lists an agent can see; add to the existing one or pick another name |
| "Item '...' not in '...'" | Item text must match exactly apart from case. Ask the agent to show the list and use the item's number |
| "The file ... can't be read" | The file is damaged, for example by a bad hand edit. Nothing is changed until it's fixed, so nothing is lost: fix the JSON in the file the error names, or restore a backup |

Back up by copying `~/.hermes/shared-lists/lists.json` and each agent's `lists/lists.json`.

Needs Linux or macOS (the file lock uses `fcntl`), and nothing beyond Python's standard library.

## Files

| File | What |
| --- | --- |
| `__init__.py` | Registers the seven tools |
| `schemas.py` | The tool descriptions the model sees |
| `store.py` | The two stores: finding the files, locking, reading, writing, and each operation |

## Licence

MIT: see [LICENSE](LICENSE).
