#!/usr/bin/env python3
"""
shopping_tool.py: maintain lists.json, the data behind the Shopping Lists site.

  python3 shopping_tool.py lists                      all lists
  python3 shopping_tool.py table LIST                 one list as markdown tables, for the chat
  python3 shopping_tool.py check                      validate everything
  python3 shopping_tool.py new LIST "Title" DATE      create a list (DATE = YYYY-MM-DD, the shopping day)
  python3 shopping_tool.py add LIST ITEMS.json        add items, or merge into items with the same id
  python3 shopping_tool.py add LIST ITEMS.json --replace   overwrite items with the same id
  python3 shopping_tool.py remove LIST ITEM_ID
  python3 shopping_tool.py notes LIST "note" "note"   set the "Before you go" notes (none = clear)
  python3 shopping_tool.py delete-list LIST

ITEMS.json is an array of items:
  {"id": "plain-flour", "section": "baking", "name": "Plain flour",
   "need": "841 g + rolling",      optional: exact total, when it differs from what you buy
   "buy": "1 kg",                  what to put in the basket, for ALL recipes together
   "uses": [{"recipe": "Amish Cookies", "amounts": ["560 g", "1080 ml", "4½ cups"], "note": "optional text"}],
   "note": "optional shop hint", "optional": true}

Merging: a use with the same recipe name is replaced, others are appended. "buy" is always
taken from the new item, so work out the new combined total first. The tool cannot add
amounts up, so it prints every merged item for you to check.
Keep ids stable: the ticks on the phone are stored by id.
"""
import argparse, json, re, sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FILE = Path(__file__).with_name("lists.json")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ITEM = {"id", "section", "name", "need", "buy", "uses", "note", "optional"}


def fail(msg):
    sys.exit("ERROR: " + msg)


def text(v):
    return isinstance(v, str) and v.strip() != ""


def validate(d):
    err, secs, seen = [], {s["id"] for s in d["sections"]}, set()
    for l in d["lists"]:
        w = l.get("id", "?")
        if not ID.match(w): err.append(f"{w}: bad list id")
        if w in seen: err.append(f"{w}: list id used twice")
        seen.add(w)
        if not text(l.get("title")): err.append(f"{w}: no title")
        try: date.fromisoformat(l["date"])
        except (KeyError, ValueError, TypeError): err.append(f"{w}: date must be YYYY-MM-DD")
        ids = set()
        for i in l["items"]:
            p = f"{w}/{i.get('id', '?')}"
            if not ID.match(str(i.get("id", ""))): err.append(f"{p}: bad item id")
            if i.get("id") in ids: err.append(f"{p}: item id used twice")
            ids.add(i.get("id"))
            if set(i) - ITEM: err.append(f"{p}: unknown fields {sorted(set(i) - ITEM)}")
            if i.get("section") not in secs: err.append(f"{p}: section must be one of {sorted(secs)}")
            for k in ("name", "buy"):
                if not text(i.get(k)): err.append(f"{p}: '{k}' is missing")
            if not isinstance(i.get("uses"), list) or not i["uses"]:
                err.append(f"{p}: needs at least one use"); continue
            for u in i["uses"]:
                if not isinstance(u, dict) or not text(u.get("recipe")): err.append(f"{p}: a use has no recipe"); continue
                if set(u) - {"recipe", "amounts", "note"}: err.append(f"{p}: unknown field in a use")
                a = u.get("amounts", [])
                if not isinstance(a, list) or not all(text(x) for x in a): err.append(f"{p}: amounts must be a list of texts")
    return err


def save(d, l=None):
    if l is not None:
        l["updated"] = datetime.now(ZoneInfo("Europe/Zurich")).isoformat(timespec="seconds")
    err = validate(d)
    if err: fail("nothing saved\n  " + "\n  ".join(err))
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def find(d, lid):
    return next((l for l in d["lists"] if l["id"] == lid), None) or fail(f"no list '{lid}'")


def use_text(u):
    return ", ".join(x for x in [" / ".join(u.get("amounts", [])), u.get("note", "")] if x) or "Not specified"


def table(d, l):
    c = lambda s: s.replace("|", "\\|")
    out = [f"## {l['title']} ({l['date']})"]
    for s in d["sections"]:
        items = [i for i in l["items"] if i["section"] == s["id"]]
        if not items: continue
        out += ["", f"### {s['emoji']} {s['name']}", "| Ingredient | Amount for recipe | Total to buy | Recipe/meal |", "|---|---|---|---|"]
        for i in items:
            many = len(i["uses"]) > 1
            am = "<br>".join((u["recipe"] + ": " if many else "") + use_text(u) for u in i["uses"])
            buy = (i["need"] + " → " if i.get("need") else "") + i["buy"] + (f"<br>{i['note']}" if i.get("note") else "")
            name = i["name"] + (" (optional)" if i.get("optional") else "")
            out.append(f"| {c(name)} | {c(am)} | {c(buy)} | {c(', '.join(u['recipe'] for u in i['uses']))} |")
    if l.get("notes"): out += ["", "**Before you go**"] + ["- " + n for n in l["notes"]]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("lists"); s.add_parser("check")
    s.add_parser("table").add_argument("list")
    x = s.add_parser("new"); [x.add_argument(a) for a in ("list", "title", "date")]
    x = s.add_parser("add"); x.add_argument("list"); x.add_argument("file"); x.add_argument("--replace", action="store_true")
    x = s.add_parser("remove"); x.add_argument("list"); x.add_argument("item")
    x = s.add_parser("notes"); x.add_argument("list"); x.add_argument("notes", nargs="*")
    s.add_parser("delete-list").add_argument("list")
    a = p.parse_args()
    d = json.loads(FILE.read_text(encoding="utf-8"))

    if a.cmd == "lists":
        for l in sorted(d["lists"], key=lambda l: l["date"]): print(f"{l['date']}  {l['id']}  {l['title']}  ({len(l['items'])} items)")
    elif a.cmd == "check":
        err = validate(d)
        if err: fail("\n  ".join(err))
        print(f"OK: {len(d['lists'])} lists, {sum(len(l['items']) for l in d['lists'])} items")
    elif a.cmd == "table":
        print(table(d, find(d, a.list)))
    elif a.cmd == "new":
        if any(l["id"] == a.list for l in d["lists"]): fail(f"list '{a.list}' already exists")
        l = {"id": a.list, "title": a.title, "date": a.date, "updated": "", "notes": [], "items": []}
        d["lists"].append(l); save(d, l); print("created", a.list)
    elif a.cmd == "add":
        l = find(d, a.list)
        new = json.loads(Path(a.file).read_text(encoding="utf-8"))
        for n in new if isinstance(new, list) else [new]:
            old = next((i for i in l["items"] if i["id"] == n.get("id")), None)
            if old is None:
                l["items"].append(n); print("added  ", n.get("id"))
            elif a.replace:
                old.clear(); old.update(n); print("replaced", n["id"])
            else:
                if not text(n.get("buy")): fail(f"{n['id']} is already on the list: give the new combined 'buy'")
                uses = {u["recipe"]: u for u in old["uses"]}
                uses.update({u["recipe"]: u for u in n.get("uses", [])})
                old.pop("need", None)  # an old total would be wrong now
                old.update({k: v for k, v in n.items() if k != "uses"}); old["uses"] = list(uses.values())
                print("merged ", n["id"], "| buy:", old["buy"], "|", "; ".join(f"{u['recipe']}: {use_text(u)}" for u in old["uses"]))
        save(d, l)
    elif a.cmd == "remove":
        l = find(d, a.list); k = [i for i in l["items"] if i["id"] != a.item]
        if len(k) == len(l["items"]): fail(f"no item '{a.item}'")
        l["items"] = k; save(d, l); print("removed", a.item)
    elif a.cmd == "notes":
        l = find(d, a.list); l["notes"] = a.notes; save(d, l); print("notes set")
    elif a.cmd == "delete-list":
        d["lists"].remove(find(d, a.list)); save(d); print("deleted", a.list)


if __name__ == "__main__":
    main()
