# Nutrisho

[![Server CI](https://github.com/gotofritz/nutrisho-django-prototype/actions/workflows/server.yml/badge.svg)](https://github.com/gotofritz/nutrisho-django-prototype/actions/workflows/server.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/gotofritz/nutrisho-django-prototype/badges/coverage.json)](https://github.com/gotofritz/nutrisho-django-prototype/actions/workflows/server.yml)
[![License: 0BSD](https://img.shields.io/badge/license-0BSD-green.svg)](LICENSE.md)

A personal recipe manager. Browse, edit, and organise your recipes in one place.

---

## What it does

- Keeps each person's recipes in their own account, behind a login
- Write, edit, duplicate and delete recipes; every field, step and ingredient
  is edited in place on the recipe page. A deleted recipe goes to the Trash:
  Undo it straight away, or restore it from there later
- Group ingredients, note a substitute (**2 onions or shallots**), give steps
  optional titles, and merge or split steps
- Tag recipes, give each a cuisine and a source; a web address links to the page
- Search from the box at the top of every page, and filter by cuisine or tag
- Show a recipe for a different number of servings without changing it
- Write each ingredient once and read **1 onion**, **2 onions** as the quantity
  needs
- Draw on shared ingredient, tag and cuisine lists plus your own private
  ingredients and tags; staff keep the shared ones tidy with the ingredient
  clean-up tool
- Print a recipe, and back up the whole database with one command

---

## Searching

Type a few words in the search box: `aubergine pasta` lists every recipe with
aubergine **or** pasta in its title, description, ingredients, tags or cuisine,
the recipes with both first. Words match from their start, so `pea` finds peas
but not chickpeas, and a plural finds the singular (`aubergines`). Quote a
phrase (`"olive oil"`) and put a minus before a word to leave it out
(`-mushroom`). On the recipe list you can also search titles or ingredients
only ("what can I cook with this aubergine?") and filter by cuisine or tag.
Opening a result keeps the search, so the recipe page's previous/next arrows
walk the results.

---

## Backing up

Recipes live in the database, nowhere else. To take a copy:

```bash
make -C server backup
```

This writes the whole database — every recipe, ingredient and user — to
`server/docs/dump-<date>-<time>.sql`, and refreshes the table layout in
`server/docs/schema.sql`. The dump stays on your machine (git ignores it); keep it
somewhere safe. To restore one, stop the app and move the old database aside
first, together with its `db.sqlite3-wal` and `db.sqlite3-shm` files if they
are there, then:

```bash
cd server
sqlite3 db.sqlite3 < docs/dump-20261030-001904.sql
```

The database is `server/db.sqlite3`. While the app runs, recent changes can sit
in `db.sqlite3-wal` rather than `db.sqlite3`. Never delete that file, and never copy `db.sqlite3` on its own as
a backup: use `make -C server backup`, which always sees every saved change.

---

## Editing recipes

Inline editing is available on every recipe detail page. Click any field, step, ingredient, or group header to edit it in place. Changes save immediately without a page reload.

A step can carry a **title** — the heading some recipes put in front of the
instruction, like `RAGÚ` or `FOR THE STOCK`. It is optional: leave it empty and
the step reads exactly as before. Recipes imported with the heading buried in
the text (`<u>RAGÚ</u>: Sauté the beef`) were split out in one pass, so the
heading is now its own field, no longer shouted.

The title and the short blurb take a little formatting, written as HTML tags.
The title accepts underline (`<u>…</u>`) and strikethrough (`<s>…</s>`); the
blurb accepts those plus bold (`<b>…</b>`) and italic (`<i>…</i>`), and keeps
the new lines you type (a `<br>` works too). Any other tag is dropped and its
text kept, and a tag you forget to close is closed for you. The browser tab and
the delete prompt show the title as plain text.

You can also:
- Add and delete steps
- Add ingredients to any group
- Add and delete ingredient groups

Removing the last ingredient from a group removes the group with it, as does
moving every ingredient out of one. A recipe's final group always stays, even
when empty — the **+ Add ingredient** button lives inside a group, so a recipe
with none would have nowhere to add to.

---

## Cleaning up ingredients

Ingredients are shared by every recipe, so the same thing can end up stored more
than once — `aubergine` and `eggplant`, `onion` and `onions`, `Onion` and `onion`.

The tool is for staff, since a change reaches every recipe that uses the
ingredient. **Manage ingredients** on the recipe list opens it — or **Clean up
duplicates** on the Ingredients page in Django admin, if that is where you
started. Four columns, left to right: the actions, every ingredient, the recipes
that use whichever ones you tick, and a read-only preview of whichever recipe you
click. When only one recipe matches it opens in the preview on its own; change the
selection or the search and the preview clears with it.
So you can see exactly what a clean-up would touch before committing to it.

Tick one or more ingredients, then:

- **Edit** — rename them, set their family and dietary constraint, or give them a
  plural. Editing one ingredient, Save closes the panel and returns you to the
  columns; editing several, each panel saves on its own and the rest stay open,
  so **Done** is how you leave.
- **Delete** — remove them. If recipes still use one you have to pick a
  replacement, and every mention moves across, including "or use this instead"
  substitutes.
- **Merge** — choose the name to keep; the others fold into it and their recipes
  follow, and their names become its aliases (see **Alias**), so typing one still
  finds it. Renaming the survivor afterwards is a separate Edit.
- **Merge plural** — for exactly two rows that are the same ingredient written
  singular and plural, `apple` and `apples`. Say which one is the singular (the
  likely one is already picked) and it survives, the other one's recipes follow,
  and **the other one's spelling becomes its plural**. Nothing is lost: the name
  that leaves column 2 is the one the recipe page writes above a quantity of 1.
  Plain Merge would drop it and leave the plural to be guessed from the name,
  which is wrong for anything the rule does not cover.
- **Alias** — for exactly one ingredient: list, add or remove the other names it
  goes by, `eggplant` for `aubergine`. Typing an alias, or its plural, in a recipe
  stores the ingredient itself, so recipes always read `aubergine`. Add an alias
  that already exists as an ingredient and that ingredient is merged in, recipes
  and all. Aliases belong to global ingredients: promote a private one first.

Every Delete, Merge, Merge plural, Promote and Alias is listed under **Recent
changes** in the first column. **Undo** on the newest one puts it back exactly:
the ingredients return, ticked, and every recipe that used them points at them
again, unless someone has changed that line since. Undo again to step further
back.

Typing in the search box filters the list; the counts above each column tell you
how many ingredients matched and how many you have selected.

The checkbox in the ingredient column's header selects or clears everything
currently listed — what the search box and the filter below leave, not the whole
table. It shows a tick when all of them are selected, a dash when only some are.

**Unused only** narrows the list to orphans — ingredients no recipe mentions at
all. They pile up on their own: renaming an ingredient on a recipe leaves the old
spelling behind, as does removing the last recipe that used one, and imports add
their own. Tick the filter, select the lot, Delete.

**Plural pairs only** narrows the list to ingredients stored twice, once
singular and once plural — `onion` alongside `onions`. The plural row is always
the one to lose: see *Plurals* below. Tick the filter, select a pair, **Merge
plural**.

British spelling is the canonical one, and ingredient names must now be unique
ignoring case — `Onion` and `onion` can no longer both exist. If your database
predates that rule, list the clashes **before** migrating:

```bash
make -C server manage ARGS="find_ingredient_duplicates"
```

Merge whatever it reports with the tool above, then run the migration. The same
command also lists any singular/plural pairs it finds.

---

## Plurals

A plural is not a different ingredient — it is how one ingredient reads at a
quantity other than 1. Recipes store `onion` once and the page writes **1
onion** or **2 onions** as the quantity requires. Doubling a recipe therefore
reads correctly without anything being stored twice.

This only happens when there is no unit: `2 onions`, but `200 g onion`, never
`200 g onions`. A quantity you have not filled in stays singular.

The plural is worked out from the name — `tomato` → `tomatoes`, `leaf` →
`leaves`, `chilli` → `chillies`. English being what it is, the rule misses some:
give the ingredient a **plural** of its own in the Edit panel to fix one
(`avocado` → `avocados`). Setting the plural to the singular is how you stop a
word inflecting at all, for a `broccoli` or a `fish`. **Merge plural** fills the
same field in for you, from the row it merges away.

Nothing about this is stored on the recipe: the database always holds the
singular.

Typing a plural in a recipe finds the singular: with `onion` stored, `2 onions`
links `onion` rather than creating an `onions` ingredient.

---

## Units

Units come from a shared list, so `Tbsp`, `tbsp.`, `tbs` and `tablespoons` are
all stored as `tbsp`. Type any of them in a recipe and the right unit is picked;
the field suggests the rest. Units read in the plural like ingredients do (**1
clove**, **2 cloves**), while abbreviations stay as they are (**200 g**).

Sizes and amounts are not units: put `small` or `large` under preparation, and
`to taste` in the note, with no quantity. The editor tells you if you type one
in the unit field. A unit that is not on the list (`punnet`) becomes your own:
only you see it, until staff add it to the shared list. Staff look after the
units under **Config → Units**: add, rename, merge or delete them, give them
other spellings, and share the ones users made.

Units typed before the list existed are still shown as typed. To move them onto
the list, review what would change, then apply it:

```bash
make -C server manage ARGS="normalise_units"          # dry run: each value and what it becomes
make -C server manage ARGS="normalise_units --apply"
```

Anything it does not recognise is left alone: add it as another spelling of a
unit in the admin, or fix the recipe, and run it again.

Ingredients have other names too: **eggplant** is **aubergine**, **soy sauce**
is **soya sauce**. Staff add these as aliases in the ingredient tool, and a
built-in list of common ones, mostly American names for British ones, can be
added in one go. Review it, then apply it:

```bash
make -C server manage ARGS="add_ingredient_synonyms"          # dry run: each alias and what it means
make -C server manage ARGS="add_ingredient_synonyms --apply"
```

It adds an alias only for an ingredient already on the shared list, folds in
any ingredient of that name (a recipe that used it then uses the shared one),
and leaves a name already aliased to something else alone. It shows in the
ingredient tool's history, where Undo takes the whole run back.

---

## License

[0BSD](LICENSE.md) — do whatever you like with it.

---

_Developer? See the [Developer Guide](docs/developer-guide.md)._
